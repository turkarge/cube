import unittest, tempfile, subprocess, platform, sys
from pathlib import Path
from struct import unpack
from logic import Node, LogicGenome, MAX
from embryo import Embryo, Life
from forge import compile_elf

@unittest.skipUnless(sys.platform=="linux" and platform.machine() in ("x86_64","amd64"),"Linux x86-64 required")
class ForgeTests(unittest.TestCase):
    def execute(self,e,steps):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"organism"
            p.write_bytes(compile_elf(e,steps)); p.chmod(0o700)
            return subprocess.run([str(p)],capture_output=True,timeout=5)
    def compare(self,e,steps):
        life=Life(e); expected=list(life.outputs)
        for _ in range(steps): expected.extend(life.step())
        r=self.execute(e,steps)
        self.assertEqual(r.returncode,0)
        self.assertEqual(unpack("<"+"q"*len(expected),r.stdout),tuple(expected))
    def test_counter(self):
        self.compare(Embryo(LogicGenome((Node(0),Node(0,literal=1),Node(2,0,1))),(),((0,2),),(0,2)),5)
    def test_all_ops(self):
        g=LogicGenome((Node(0,literal=-7),Node(0,literal=3),Node(2,0,1),Node(3,0,1),Node(4,0,1),Node(5,0,1),Node(6,0,1),Node(7,5,6),Node(8,7)))
        self.compare(Embryo(g,(),(),tuple(range(9))),2)
    def test_simultaneous(self):
        self.compare(Embryo(LogicGenome((Node(0,literal=1),Node(0,literal=2))),(),((0,1),(1,0)),(0,1)),3)
    def test_overflow(self):
        g=LogicGenome((Node(0,literal=MAX-1),Node(0,literal=1),Node(2,0,1)))
        r=self.execute(Embryo(g,(),((0,2),),(2,)),1)
        self.assertEqual(r.returncode,2); self.assertEqual(unpack("<q",r.stdout),(MAX,))
    def test_initial_overflow(self):
        g=LogicGenome((Node(0,literal=MAX),Node(0,literal=2),Node(4,0,1)))
        r=self.execute(Embryo(g,(),(),(2,)),0)
        self.assertEqual(r.returncode,2); self.assertEqual(r.stdout,b"")
    def test_reject_writable(self):
        with self.assertRaises(ValueError): compile_elf(Embryo(LogicGenome((Node(0),)),(0,),(),(0,)))
    def test_budget(self):
        with self.assertRaises(ValueError): compile_elf(Embryo(LogicGenome((Node(0),)),(),(),(0,)),101)
    def test_determinism(self):
        e=Embryo(LogicGenome((Node(0),)),(),(),(0,))
        self.assertEqual(compile_elf(e),compile_elf(e))
        self.assertTrue(compile_elf(e).startswith(b"\x7fELF"))

if __name__=="__main__": unittest.main()
