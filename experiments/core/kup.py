"""Reference CLI: verify or run a standalone binary organism."""
import argparse
import json
from pathlib import Path
from embryo import Embryo, Life

def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("verify","run"))
    p.add_argument("file",type=Path)
    p.add_argument("--steps",type=int,default=0)
    p.add_argument("--allow",type=int,action="append",default=[])
    p.add_argument("--input",default="{}")
    a=p.parse_args(argv)
    try:
        if not 0<=a.steps<=10000: raise ValueError("invalid step budget")
        with a.file.open("rb") as f: raw=f.read(10001)
        if len(raw)>10000: raise ValueError("file too large")
        e=Embryo.decode(raw)
        if a.action=="verify":
            print(json.dumps({"valid":True,"nodes":len(e.genome.nodes),"writable":e.writable,"outputs":e.outputs}))
            return 0
        values=json.loads(a.input)
        if type(values) is not dict or any(not k.isascii() or not k.isdecimal() or str(int(k))!=k for k in values):
            raise ValueError("invalid input map")
        updates={int(k):v for k,v in values.items()}
        if updates and a.steps==0: raise ValueError("input requires a step")
        life=Life(e,a.allow)
        print(json.dumps({"time":life.time,"outputs":life.outputs}))
        for i in range(a.steps):
            life.step(updates if i==0 else None)
            print(json.dumps({"time":life.time,"outputs":life.outputs}))
        return 0
    except (ValueError,OSError,OverflowError) as error:
        p.exit(2,str(error)+"\n")

if __name__=="__main__": main()
