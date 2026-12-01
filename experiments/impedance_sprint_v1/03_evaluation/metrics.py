"""Full-rate paired motor/speed/push pilot; no policy training or physics edits."""
from concurrent.futures import ProcessPoolExecutor
import csv,gzip,hashlib,json,os,sys
from pathlib import Path
import numpy as np
import torch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
DATA=HERE/'hpc_results/heldout'

from bridge import ExactEnv


class Env(ExactEnv):
    def __init__(self,*args,**kw):
        super().__init__(*args,**kw);self.pending=None;self.writer=None
        self.n=0;self.excess=np.zeros(16);self.brake_bad=np.zeros(16);self.drive_bad=np.zeros(16)
        self.peak=np.zeros(16);self.tau2=0.;self.rows=[];self.roll=0.;self.impulse=np.zeros(3)
        self.stop_violation=0.;self.speed_peak=np.zeros(16);self.motor_side_sum=0.;self.pitch=0.
    def reset(self,scenario=None,seed=None,**kw):
        build=self.driver.build_context
        def configured(args):
            args.push_force_n=scenario.get('push_force_n',0.)
            args.push_dir=[0,1,0];args.push_start_s=3.;args.push_dur_s=.1
            return build(args)
        self.driver.build_context=configured
        try:return super().reset(scenario,seed,**kw)
        finally:self.driver.build_context=build
    def motor(self,q,dq,desired,low,high):
        super().motor(q,dq,desired,low,high)
        self.pending=(q.copy(),dq.copy(),desired.copy(),low.copy(),high.copy())
    def after_physics(self,data):
        stop=super().after_physics(data);c=self.context
        adr=int(c.model.jnt_qposadr[c.bjid]);r=self.driver._rot_from_quat(data.qpos[adr+3:adr+7])
        self.roll=max(self.roll,abs(float(np.degrees(np.arctan2(r[2,1],r[2,2])))))
        self.pitch=max(self.pitch,abs(float(np.degrees(np.arctan2(-r[2,0],np.hypot(r[2,1],r[2,2]))))))
        self.impulse+=data.xfrc_applied[c.base_id,:3]*float(c.model.opt.timestep)
        if self.pending is not None:
            q,dq,req,lo,hi=self.pending;app=data.ctrl[c.act_idx].copy()
            ex=np.maximum(req-hi,0)+np.maximum(lo-req,0);bad=ex>5.
            self.n+=1;self.excess+=bad;self.brake_bad+=bad&(req*dq<0);self.drive_bad+=bad&(req*dq>=0)
            self.peak=np.maximum(self.peak,ex);self.tau2+=float(np.sum(app[np.arange(16)%4!=3]**2))
            self.speed_peak=np.maximum(self.speed_peak,np.abs(dq))
            gear=np.array([1,1,2,1]*4);legmask=np.arange(16)%4!=3
            self.motor_side_sum+=float(np.mean((app[legmask]/gear[legmask]/38.71)**2))
            limits=c.model.jnt_range[c.model.dof_jntid[c.dof_idx]];leg=np.arange(16)%4!=3
            self.stop_violation=max(self.stop_violation,float(np.maximum(limits[leg,0]-q[leg],0).max()),float(np.maximum(q[leg]-limits[leg,1],0).max()))
            self.writer.writerow([float(data.time),*q,*dq,*req,*app,*lo,*hi])
        return stop
    def observation(self,obs,base,data,command):
        result=super().observation(obs,base,data,command)
        self.rows.append(dict(time=float(data.time),vx=self.last_metrics['vx'],vy=self.last_metrics['vy'],
                              tracking=(self.last_metrics['vx']-float(command[0]))**2+(self.last_metrics['vy']-float(command[1]))**2+.25*(self.last_metrics['wz']-float(command[2]))**2))
        return result
