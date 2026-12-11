"""Direct x86-64 Linux ELF emitter with bounded streaming input."""
import argparse
from pathlib import Path
from struct import pack
from embryo import Embryo

class Code:
    def __init__(self): self.b=bytearray(); self.labels={}; self.fix=[]
    def emit(self,b): self.b.extend(b)
    def label(self,name): self.labels[name]=len(self.b)
    def jump(self,op,name):
        self.emit(op); self.fix.append((len(self.b),name)); self.emit(bytes(4))
    def finish(self):
        for pos,name in self.fix: self.b[pos:pos+4]=pack("<i",self.labels[name]-pos-4)
        return bytes(self.b)
    def load(self,i): self.emit(b"\x48\x8b\x84\x24"+pack("<i",8*i))
    def store(self,i): self.emit(b"\x48\x89\x84\x24"+pack("<i",8*i))
    def immediate(self,v): self.emit(b"\x48\xb8"+pack("<q",v))

def compile_elf(e,steps=0):
    """Compile a bounded stream; each step reads one input record from stdin."""
    e.validate()
    if type(steps) is not int or not 0<=steps<=1000000: raise ValueError("invalid step count")
    c=Code(); n=len(e.genome.nodes); scratch=n; out=n+len(e.feedback)
    inp=out+len(e.outputs); counter=inp+len(e.writable)
    stack=8*(counter+1)
    c.emit(b"\x48\x81\xec"+pack("<I",stack))
    def derive():
        for i,node in enumerate(e.genome.nodes):
            op=node.op
            if op<2: continue
            c.load(node.a)
            if op==8:
                c.emit(b"\x48\x83\xf0\x01")
            else:
                c.emit(b"\x48\x8b\x8c\x24"+pack("<i",8*node.b))
                if op in (2,3,4):
                    c.emit({2:b"\x48\x01\xc8",3:b"\x48\x29\xc8",4:b"\x48\x0f\xaf\xc1"}[op])
                    c.jump(b"\x0f\x80","overflow")
                elif op in (5,6):
                    c.emit(b"\x48\x39\xc8"+(b"\x0f\x94\xc0" if op==5 else b"\x0f\x9c\xc0")+b"\x48\x0f\xb6\xc0")
                elif op==7: c.emit(b"\x48\x21\xc8")
            c.store(i)
    def output(t):
        for j,i in enumerate(e.outputs): c.load(i); c.store(out+j)
        c.emit(b"\x48\x8d\xb4\x24"+pack("<i",8*out))
        c.emit(b"\xba"+pack("<I",8*len(e.outputs)))
        c.label("write"+str(t))
        c.emit(b"\xb8\x01\x00\x00\x00\xbf\x01\x00\x00\x00\x0f\x05\x48\x85\xc0")
        c.jump(b"\x0f\x8e","ioerror")
        c.emit(b"\x48\x01\xc6\x48\x29\xc2")
        c.jump(b"\x0f\x85","write"+str(t))
    for i,node in enumerate(e.genome.nodes):
        if node.op<2: c.immediate(node.literal); c.store(i)
    derive(); output(0)
    c.immediate(steps); c.store(counter)
    c.label("loop"); c.load(counter); c.emit(b"\x48\x85\xc0"); c.jump(b"\x0f\x84","normal")
    # Emit one loop body, irrespective of the configured step budget.
    if True:
        if e.writable:
            c.emit(b"\x48\x8d\xb4\x24"+pack("<i",8*inp))
            c.emit(b"\xba"+pack("<I",8*len(e.writable)))
            c.label("read")
            c.emit(b"\x31\xc0\x31\xff\x0f\x05\x48\x85\xc0")
            c.jump(b"\x0f\x8e","ioerror")
            c.emit(b"\x48\x01\xc6\x48\x29\xc2"); c.jump(b"\x0f\x85","read")
            for j,i in enumerate(e.writable):
                c.load(inp+j)
                if e.genome.nodes[i].op==1:
                    c.emit(b"\x48\x83\xf8\x01"); c.jump(b"\x0f\x87","badinput")
        for j,(a,b) in enumerate(e.feedback): c.load(b); c.store(scratch+j)
        for j,(a,b) in enumerate(e.feedback): c.load(scratch+j); c.store(a)
        for j,i in enumerate(e.writable): c.load(inp+j); c.store(i)
        derive(); output(1)
        c.load(counter); c.emit(b"\x48\x83\xe8\x01"); c.store(counter); c.jump(b"\xe9","loop")
    for name,status in (("normal",0),("overflow",2),("ioerror",3),("badinput",4)):
        c.label(name); c.emit(b"\xb8\x3c\x00\x00\x00\xbf"+pack("<I",status)+b"\x0f\x05")
    code=c.finish()
    base=0x400000; offset=64+2*56; size=offset+len(code)
    ident=b"\x7fELF\x02\x01\x01"+bytes(9)
    header=pack("<16sHHIQQQIHHHHHH",ident,2,62,1,base+offset,64,0,0,64,56,2,0,0,0)
    load=pack("<IIQQQQQQ",1,5,0,base,base,size,size,4096)
    stackph=pack("<IIQQQQQQ",0x6474e551,6,0,0,0,0,0,16)
    return header+load+stackph+code

def main():
    p=argparse.ArgumentParser()
    p.add_argument("genome",type=Path); p.add_argument("output",type=Path); p.add_argument("--steps",type=int,default=0)
    a=p.parse_args()
    try:
        with a.genome.open("rb") as f: raw=f.read(10001)
        if len(raw)>10000: raise ValueError("file too large")
        result=compile_elf(Embryo.decode(raw),a.steps)
        with a.output.open("xb") as f: f.write(result)
        a.output.chmod(0o700)
    except (ValueError,OSError) as err: p.exit(2,str(err)+"\n")
if __name__=="__main__": main()
