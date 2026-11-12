"""Rebuildable bundle of frozen experts and a sensor-only traction gate."""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path
import torch
import yaml
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.stride_control.export_mixture import build_bundle, build_expert, expert_spec
from iterations.stride_control.sprint import SprintAdapter
from iterations.stride_control.policy import PoseControlPolicy
from iterations.stride_control.traction import TractionClassifier, TractionPolicy
from iterations.stride_control.feasible import FeasibleTargets


def build_traction(bundle):
    if bundle['format']!='stride_traction_policy_v1':raise ValueError('Unknown format')
    classifiers=[]
    for state in bundle['classifier']['models']:
        model=TractionClassifier(state['mean'],state['scale']);model.load_state_dict(state)
        classifiers.append(model)
    grip_classifiers=[]
    for state in bundle.get('grip_classifier',{}).get('models',[]):
        model=TractionClassifier(state['mean'],state['scale']);model.load_state_dict(state)
        grip_classifiers.append(model)
    spec=bundle['sprint']
    base=bundle['baseline']
    baseline=(PoseControlPolicy(build_expert(base['control']),build_expert(base['pose']),**base['pose_gate'])
        if base['format']=='stride_pose_control_v1' else build_bundle(base))
    sprint=SprintAdapter(build_expert(spec['expert']),**spec['adapter'])
    if bundle.get('feasible_targets'):
        sprint=FeasibleTargets(sprint,**bundle['feasible_targets'])
    recovery=build_expert(bundle['recovery']) if 'recovery' in bundle else None
    if recovery is not None and bundle.get('recovery_targets'):
        recovery=FeasibleTargets(recovery,**bundle['recovery_targets'])
    module=TractionPolicy(baseline,build_expert(bundle['robust']),
        sprint,classifiers,
        grip_classifiers=grip_classifiers,
        recovery=recovery,
        **bundle['gate']).eval()
    if bundle.get('whole_targets'):
        module=FeasibleTargets(module,**bundle['whole_targets'])
    for parameter in module.parameters():parameter.requires_grad_(False)
    return module


def describe_composition(contract, bundle):
    """Replace inherited expert metadata with the actual deployed composition."""
    contract = copy.deepcopy(contract)
    base = bundle['baseline']
    experts = dict(control=base['control'], pose=base['pose'],
                   robust=bundle['robust'], sprint=bundle['sprint']['expert'])
    if 'recovery' in bundle:experts['recovery']=bundle['recovery']
    if base['format'] == 'stride_pose_control_v1':
        contract.pop('expert_gate', None)
    else:
        experts['baseline_fast'] = base['fast']
    contract['policy_state']['experts'] = {name: spec['state'] for name, spec in experts.items()}
    contract['sprint_adapter'] = bundle['sprint']['adapter']
    if bundle.get('feasible_targets'):
        contract['feasible_targets'] = bundle['feasible_targets']
    if bundle.get('recovery_targets'):
        contract['recovery_targets'] = bundle['recovery_targets']
    if bundle.get('whole_targets'):
        contract['whole_targets'] = bundle['whole_targets']
    if 'traction_gate' in contract:
        contract['traction_gate'].update(bundle['gate'])
        if bundle['gate'].get('filtered_confidence'):
            contract['traction_gate']['sprint_confidence_filter']='0.96*previous + 0.04*current ensemble minimum'
        if 'grip_classifier' in bundle:
            contract['traction_gate']['grip_confidence']='Separate preserved classifier ensemble controls the terrain fallback ceiling'
        if 'recovery' in bundle:
            contract['traction_gate']['recovery_expert']='Separate terrain-trained actor during disturbance cooldown or sustained low sprint confidence, above recovery_min_speed; explicit pose and noisy-observation fallback retain priority'
            contract['traction_gate']['recovery_confidence_dwell_s']=.2
            contract['traction_gate']['recovery_confidence_hold_s']=3.
    contract['composition_note'] = ('Derived deployment descriptor for frozen experts and a traction gate; '
        'original learner configurations and checkpoints are retained in the source lineage recorded by the package manifest.')
    return contract


def main():
    p=argparse.ArgumentParser()
    for name in ['baseline','robust','sprint','classifier','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--threshold',type=float,default=.995)
    p.add_argument('--control',type=Path)
    p.add_argument('--low-grip-cap',type=float,default=5.5)
    args=p.parse_args()
    if args.out.exists():raise FileExistsError(args.out)
    robust,robust_contract=expert_spec(args.robust)
    contract=yaml.safe_load((args.baseline/'deploy.yaml').read_text())
    for key in ['joint_names','actions','default_joint_pos','actuator','stiffness','damping','effort_limit','policy_dt','history_layout']:
        if contract.get(key)!=robust_contract.get(key):raise ValueError('Contract differs: '+key)
    bundle=dict(format='stride_traction_policy_v1',
        baseline=torch.load(args.baseline/'final_weights.pt',map_location='cpu',weights_only=False),
        robust=robust,sprint=torch.load(args.sprint/'final_weights.pt',map_location='cpu',weights_only=False),
        classifier=torch.load(args.classifier/'gate.pt',map_location='cpu',weights_only=False),
        gate=dict(threshold=args.threshold,warmup_s=1.5,noise_fallback=True,reset_on_backfill=True,
            low_grip_cap=args.low_grip_cap))
    if args.control:
        control,control_contract=expert_spec(args.control)
        for key in ['joint_names','actions','default_joint_pos','actuator','policy_dt','history_layout']:
            if contract.get(key)!=control_contract.get(key):raise ValueError('Control contract differs: '+key)
        old=bundle['baseline']
        bundle['baseline']=dict(format='stride_pose_control_v1',control=control,pose=old['pose'],pose_gate=old['pose_gate'])
        bundle['gate'].update(terrain_low=7.,terrain_high=7.5)
    model=build_traction(bundle);scripted=torch.jit.script(copy.deepcopy(model))
    generator=torch.Generator().manual_seed(8111);error=0.
    with torch.inference_mode():
        for i in range(1024):
            if i%128==0:model.reset();scripted.reset()
            x=torch.randn((1,360),generator=generator)
            error=max(error,float((model(x)-scripted(x)).abs().max()))
        if error>1e-5:raise ValueError(error)
    args.out.mkdir(parents=True);scripted.reset();scripted.save(str(args.out/'final.pt'))
    torch.save(bundle,args.out/'final_weights.pt')
    contract['twist_command']['lin_vel_x'][1]=8.
    contract['traction_gate']=dict(**bundle['gate'],confidence_dwell_s=.5,sprint_speed_range=[7.,7.5],
        terrain_expert_speed_range=[bundle['gate'].get('terrain_low',3.),bundle['gate'].get('terrain_high',5.)],body_disturbance_cooldown_s=3.,
        recovery_forward_cap=5.5,observations='existing gyro/gravity/joint histories only')
    contract['policy_state']['kind']='frozen_experts_and_traction_confidence_state'
    contract['policy_state']['reset']='Call reset() at episode start; full-history backfill also resets all expert and gate state.'
    contract = describe_composition(contract, bundle)
    (args.out/'deploy.yaml').write_text(yaml.safe_dump(contract,sort_keys=False))
    (args.out/'agent.yaml').write_text(yaml.safe_dump(dict(format=bundle['format'],
        rebuild='scripts.stride_control.export_traction.build_traction',classifier_ensemble=3,
        classifier_hidden=[64,32],gate=bundle['gate'],source_configs='Preserved per expert and training lineage'),sort_keys=False))
    (args.out/'manifest.json').write_text(json.dumps(dict(status='candidate_requires_closed_loop_validation',
        policy_sha256=hashlib.sha256((args.out/'final.pt').read_bytes()).hexdigest(),
        weights_sha256=hashlib.sha256((args.out/'final_weights.pt').read_bytes()).hexdigest(),
        verification_inputs=1024,maximum_action_error=error),indent=2))
    print(args.out/'final.pt')


if __name__=='__main__':main()
