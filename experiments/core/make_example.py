"""Create the canonical 71-byte counter organism."""
from pathlib import Path
from logic import Node, LogicGenome
from embryo import Embryo

if __name__=="__main__":
    e=Embryo(LogicGenome((Node(0),Node(0,literal=1),Node(2,0,1))), (1,), ((0,2),), (0,2))
    Path("counter.kup").write_bytes(e.encode())
    print("counter.kup:",len(e.encode()),"bytes")
