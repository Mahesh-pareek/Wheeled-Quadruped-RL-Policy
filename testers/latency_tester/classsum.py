import sys,re,ast,collections
src=open('final_policy/blocks.py').read(); tree=ast.parse(src)
spans=[(n.lineno,n.end_lineno,n.name) for n in tree.body if isinstance(n,ast.ClassDef)]+[(n.lineno,n.end_lineno,n.name+'()') for n in tree.body if isinstance(n,ast.FunctionDef)]
def cls(ln):
    for a,b,n in spans:
        if a<=ln<=b: return n
    return '?'
ops=collections.Counter(); us=collections.Counter()
for l in sys.stdin:
    if l.startswith('total'): print(l.strip()); continue
    m=re.match(r'\s*([\d.]+) ops\s+([\d.]+)us (.*)',l)
    if not m: continue
    mm=re.search(r'final_policy/blocks.py\((\d+)\)',m.group(3))
    p=m.group(3)
    k=cls(int(mm.group(1))) if mm else ('nets: linear' if 'linear' in p else 'nets: '+re.sub(r'.*/(\S+\.py\(\d+\)).*',r'\1',p)[:40])
    ops[k]+=float(m.group(1)); us[k]+=float(m.group(2))
for k,v in ops.most_common(int(sys.argv[1]) if len(sys.argv)>1 else 14): print(f'{k:42s} {v:6.0f} ops {us[k]:7.0f}us')
