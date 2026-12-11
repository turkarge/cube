import unittest
from logic import Node, LogicGenome, MAX
from chronos import Chronos

def counter():
    return LogicGenome((Node(0),Node(0,literal=1),Node(2,0,1)))

class ChronosTests(unittest.TestCase):
    def test_counter(self):
        o=Chronos(counter(),[(0,2)])
        for i in range(5):
            o.step(i)
            self.assertEqual(o.values[0],i+1)
        self.assertEqual(o.time,5)
    def test_simultaneous(self):
        g=LogicGenome((Node(0,literal=1),Node(0,literal=2)))
        o=Chronos(g,[(0,1),(1,0)])
        o.step(0)
        self.assertEqual(o.values,(2,1))
    def test_external(self):
        o=Chronos(counter(),[(0,2)],(1,))
        o.step(0,{1:3})
        self.assertEqual(o.values,(1,3,4))
    def test_rollback(self):
        o=Chronos(counter(),[(0,2)],(1,))
        before=o.values
        with self.assertRaises(ValueError): o.step(0,{1:MAX})
        self.assertEqual(o.values,before)
        self.assertEqual(o.time,0)
    def test_authority(self):
        o=Chronos(counter(),[(0,2)])
        with self.assertRaises(ValueError): o.step(0,{0:7})
    def test_stale(self):
        o=Chronos(counter(),[(0,2)])
        o.step(0)
        with self.assertRaises(ValueError): o.step(0)
    def test_conflicting(self):
        with self.assertRaises(ValueError): Chronos(counter(),[(0,2)],(0,))
    def test_type(self):
        g=LogicGenome((Node(0),Node(1)))
        with self.assertRaises(ValueError): Chronos(g,[(0,1)])

if __name__=="__main__": unittest.main()
