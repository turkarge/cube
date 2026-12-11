import unittest
import tempfile
import subprocess
import sys
from pathlib import Path
from logic import Node, LogicGenome, MAX
from embryo import Embryo, Life

def sample():
    return Embryo(LogicGenome((Node(0),Node(0,literal=1),Node(2,0,1))), (1,), ((0,2),), (0,2))

class EmbryoTests(unittest.TestCase):
    def test_roundtrip(self):
        e=sample()
        self.assertEqual(Embryo.decode(e.encode()),e)
        self.assertEqual(len(e.encode()),71)
    def test_steps(self):
        life=Life(Embryo.decode(sample().encode()),(1,))
        self.assertEqual(life.outputs,(0,1))
        self.assertEqual(life.step({1:3}),(1,4))
        self.assertEqual(life.step(),(4,7))
        self.assertEqual(life.time,2)
    def test_host_denial(self):
        with self.assertRaises(ValueError): Life(sample())
    def test_feedback_authority(self):
        life=Life(sample(),(1,))
        with self.assertRaises(ValueError): life.step({0:4})
        self.assertEqual(life.time,0)
    def test_overflow(self):
        life=Life(sample(),(1,))
        with self.assertRaises(ValueError): life.step({1:MAX})
        self.assertEqual(life.outputs,(0,1))
    def test_malformed(self):
        raw=sample().encode()
        for bad in (raw[:-1],raw+b"x",b"BAD!"+raw[4:]):
            with self.assertRaises(ValueError): Embryo.decode(bad)
    def test_noncanonical(self):
        e=sample()
        with self.assertRaises(ValueError): Embryo(e.genome,e.writable,e.feedback,(2,0)).encode()
    def test_conflict(self):
        e=sample()
        with self.assertRaises(ValueError): Embryo(e.genome,(0,),e.feedback,e.outputs).encode()
    def test_cli(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/"counter.kup"
            path.write_bytes(sample().encode())
            cli=Path(__file__).with_name("kup.py")
            r=subprocess.run([sys.executable,str(cli),"run",str(path),"--allow","1","--steps","2"],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertIn('"outputs": [2, 3]',r.stdout)

if __name__=="__main__": unittest.main()
