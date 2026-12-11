import tempfile
import unittest
from pathlib import Path
from logic import LogicGenome, Node, MAX
from synapse import Rule, Synapse

def product():
    return Rule(LogicGenome((Node(0),Node(0),Node(4,0,1))),
                ((0,("order","qty")),(1,("order","price"))),
                ((2,("order","total")),))

def threshold():
    return Rule(LogicGenome((Node(0),Node(0,literal=100),Node(6,1,0))),
                ((0,("order","total")),),((2,("order","large")),))

class SynapseTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.path=Path(t.name)/"data.kupn"
        self.db=Synapse(self.path,(threshold(),product()))
    def put(self,attrs):
        t=self.db.begin(); t.put("order",attrs); return t.commit()
    def test_atomic_chain(self):
        self.put({"qty":3,"price":40})
        self.assertEqual(self.db.get("order"),{"qty":3,"price":40,"total":120,"large":True})
        self.assertEqual(self.db.last_evaluated,2)
        self.assertEqual(self.db.revision,1)
    def test_reopen(self):
        self.put({"qty":2,"price":40})
        o=Synapse(self.path,(product(),threshold()))
        self.assertEqual(o.get("order")["total"],80)
        self.assertFalse(o.get("order")["large"])
    def test_overflow(self):
        self.put({"qty":2,"price":40})
        before=self.path.read_bytes()
        with self.assertRaises(ValueError): self.put({"qty":MAX,"price":2})
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual(self.db.revision,1)
    def test_missing(self):
        with self.assertRaises(ValueError): self.put({"qty":2})
        self.assertEqual(self.db.revision,0)
    def test_type(self):
        with self.assertRaises(ValueError): self.put({"qty":True,"price":2})
    def test_no_change(self):
        self.put({"qty":2,"price":40})
        self.db.begin().commit()
        self.assertEqual(self.db.last_evaluated,0)
    def test_output_tamper(self):
        self.put({"qty":2,"price":40})
        self.put({"qty":2,"price":40,"total":999,"large":True})
        self.assertEqual(self.db.get("order")["total"],80)
        self.assertFalse(self.db.get("order")["large"])
    def test_duplicate_writer(self):
        with self.assertRaises(ValueError): Synapse(self.path,(product(),product()))
    def test_cycle(self):
        a=Rule(LogicGenome((Node(0),)),((0,("x","a")),),((0,("x","b")),))
        b=Rule(LogicGenome((Node(0),)),((0,("x","b")),),((0,("x","a")),))
        with self.assertRaises(ValueError): Synapse(self.path,(a,b))
    def test_initial_sync(self):
        from morphology import Morphology
        o=Morphology(self.path)
        t=o.begin(); t.put("order",{"qty":2,"price":40,"total":999,"large":True}); t.commit()
        s=Synapse(self.path,(product(),threshold()))
        s.begin().commit()
        self.assertEqual(s.get("order")["total"],80)

if __name__=="__main__": unittest.main()
