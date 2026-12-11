import unittest
from logic import Node, LogicGenome, Reactive, MAX

def sample():
    return LogicGenome((Node(0,literal=5),Node(0,literal=3),Node(2,0,1),Node(0,literal=10),Node(6,2,3),Node(1,literal=1),Node(7,4,5),Node(8,6)))

class LogicTests(unittest.TestCase):
    def test_roundtrip(self):
        g=sample()
        self.assertEqual(LogicGenome.decode(g.encode()),g)
        self.assertEqual(len(g.encode()),111)
    def test_initial(self):
        self.assertEqual(Reactive(sample()).values,(5,3,8,10,True,True,True,False))
    def test_reactive(self):
        o=Reactive(sample(),(0,1))
        self.assertEqual(o.environment(0,{0:9}),(2,4,6,7))
        self.assertEqual(o.values[-1],True)
    def test_unchanged_propagation(self):
        o=Reactive(sample(),(0,1))
        self.assertEqual(o.environment(0,{0:6,1:2}),(2,))
    def test_unauthorized(self):
        o=Reactive(sample(),(0,))
        with self.assertRaises(ValueError): o.environment(0,{1:4})
        self.assertEqual(o.revision,0)
    def test_overflow_atomic(self):
        o=Reactive(sample(),(0,))
        before=o.values
        with self.assertRaises(ValueError): o.environment(0,{0:MAX})
        self.assertEqual(o.values,before)
        self.assertEqual(o.revision,0)
    def test_wrong_type(self):
        o=Reactive(sample(),(0,))
        with self.assertRaises(ValueError): o.environment(0,{0:True})
    def test_forward_reference(self):
        with self.assertRaises(ValueError): LogicGenome((Node(2,0,0),)).encode()
    def test_type_validation(self):
        with self.assertRaises(ValueError): LogicGenome((Node(1),Node(2,0,0))).encode()
    def test_malformed(self):
        raw=sample().encode()
        for data in (raw[:-1],raw+b"x",raw[:4]+b"\x02"+raw[5:]):
            with self.assertRaises(ValueError): LogicGenome.decode(data)
    def test_stale(self):
        o=Reactive(sample(),(0,))
        o.environment(0,{0:5})
        with self.assertRaises(ValueError): o.environment(0,{0:4})
    def test_arithmetic(self):
        g=LogicGenome((Node(0,literal=7),Node(0,literal=2),Node(3,0,1),Node(4,2,1),Node(5,0,1)))
        self.assertEqual(Reactive(g).values,(7,2,5,10,False))

if __name__=="__main__": unittest.main()
