import unittest
from cell import Cell, Edge, Genome
from routed import Network
from homeostasis import Homeostasis

def tricky():
    return Genome((Cell(1,1,0,1,0),Cell(2,1,0,1,0),Cell(3,0,1,1,0),Cell(4,0,1,1,0)),1,(Edge(1,3,1),Edge(1,4,1),Edge(2,3,1)))

def pair():
    return Genome((Cell(1,4,2,4,0),Cell(2,0,2,4,0)),1,(Edge(1,2,1),Edge(2,1,1)))

class HomeostasisTests(unittest.TestCase):
    def test_global_assignment(self):
        self.assertEqual(Network(tricky()).live(),("blocked",1))
        o=Homeostasis(tricky())
        self.assertEqual(o.live(),("fulfilled",2))
        self.assertEqual(o.state,{1:0,2:0,3:1,4:1})
    def test_new_target(self):
        o=Homeostasis(pair(),(1,2))
        self.assertEqual(o.live(),("fulfilled",2))
        o.environment(o.revision,{1:4,2:0})
        self.assertEqual(o.live(),("fulfilled",2))
        self.assertEqual(o.state,{1:4,2:0})
    def test_disturbance(self):
        o=Homeostasis(pair(),(1,2))
        o.live()
        o.environment(o.revision,{}, {1:0,2:4})
        self.assertEqual(o.live(),("fulfilled",2))
    def test_unauthorized(self):
        o=Homeostasis(pair(),(1,))
        with self.assertRaises(ValueError): o.environment(0,{2:1})
        self.assertEqual(o.revision,0)
    def test_atomic_rejection(self):
        o=Homeostasis(pair(),(1,2))
        for targets,values in [({1:3},{}),({1:5,2:-1},{}),({}, {1:3}),({1:True,2:3},{})]:
            with self.assertRaises(ValueError): o.environment(0,targets,values)
            self.assertEqual(o.state,{1:4,2:0})
            self.assertEqual(o.revision,0)
            self.assertEqual(o.potential(),4)
    def test_stale(self):
        o=Homeostasis(pair(),(1,2))
        o.tick()
        with self.assertRaises(ValueError): o.environment(0,{1:4,2:0})
    def test_no_partial_commit(self):
        g=tricky()
        o=Homeostasis(Genome(g.cells,1,(Edge(1,3,1),)))
        self.assertEqual(o.live(),("blocked",0))
        self.assertEqual(o.state,{1:1,2:1,3:0,4:0})
    def test_revision(self):
        o=Homeostasis(pair(),(1,2))
        o.environment(0,{1:2,2:2})
        o.live()
        self.assertEqual(o.revision,3)

if __name__ == "__main__": unittest.main()
