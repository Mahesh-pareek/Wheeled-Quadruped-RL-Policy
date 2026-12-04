"""Remove optional TorchScript source locations, checking exact action parity."""
import argparse
import hashlib
import io
import json
import zipfile
from pathlib import Path
import torch


def sanitize(root):
    torch.set_num_threads(1)
    cache={};reports=[]
    for path in sorted(root.rglob('*.pt')):
        if not zipfile.is_zipfile(path):continue
        original=path.read_bytes();before=hashlib.sha256(original).hexdigest()
        with zipfile.ZipFile(io.BytesIO(original)) as archive:
            removed=[n for n in archive.namelist() if n.endswith('.debug_pkl')]
            if not removed:continue
            if before in cache:
                cleaned=cache[before]
            else:
                buffer=io.BytesIO()
                with zipfile.ZipFile(buffer,'w') as output:
                    for item in archive.infolist():
                        if item.filename not in removed:output.writestr(item,archive.read(item.filename))
                cleaned=buffer.getvalue()
                a=torch.jit.load(io.BytesIO(original)).eval();b=torch.jit.load(io.BytesIO(cleaned)).eval()
                generator=torch.Generator().manual_seed(13411)
                with torch.inference_mode():
                    for i in range(1024):
                        if i%64==0:
                            if hasattr(a,'reset'):a.reset();b.reset()
                        obs=torch.randn((1,360),generator=generator)
                        torch.testing.assert_close(a(obs),b(obs),rtol=0,atol=0)
                cache[before]=cleaned
        path.write_bytes(cleaned)
        after=hashlib.sha256(cleaned).hexdigest()
        reports.append(dict(path=path.relative_to(root).as_posix(),original_sha256=before,
            sanitized_sha256=after,removed_debug_records=len(removed),verification_inputs=1024,
            maximum_action_error=0.))
        manifest=path.with_name('manifest.json')
        if path.name=='final.pt' and manifest.exists():
            data=json.loads(manifest.read_text())
            if data.get('policy_sha256')==before:
                data['original_policy_sha256']=before;data['policy_sha256']=after
                manifest.write_text(json.dumps(data,indent=2)+'\n')
    (root/'debug_strip_verification.json').write_text(json.dumps(reports,indent=2)+'\n')
    print(json.dumps(dict(exports=len(reports),unique_exports=len(cache),exact_parity=True)))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);sanitize(p.parse_args().root)
