import unittest
from cell import Cell, Edge, Genome
from regeneration import Regeneration

def diamond():
    return Genome((Cell(1,4,0,4,0),Cell(2,0,0,0,0),Cell(3,0,0,0,0),Cell(4,0,4,4,0)),1,(Edge(1,2,1),Edge(1,3,1),Edge(2,4,1),Edge(3,4,1)))

class RegenerationTests(unittest.TestCase):
    def test_reroute(self):
        o=Regeneration(diamond())
        o.tick()
        self.assertEqual(o.last_route,((1,2,4),1))
        o.report(o.revision,failed=[(2,4)])
        self.assertEqual(o.health()["status"],"viable")
        o.tick()
        self.assertEqual(o.last_route,((1,3,4),1))
        self.assertEqual(o.live(),("fulfilled",2))
    def test_blocked_and_restored(self):
        o=Regeneration(diamond())
        o.report(0,failed=[(1,2),(1,3)])
        self.assertEqual(o.health()["status"],"blocked")
        self.assertEqual(o.live(),("blocked",0))
        self.assertEqual(o.state[1],4)
        o.report(1,restored=[(1,3)])
        self.assertEqual(o.live(),("fulfilled",4))
    def test_atomic_invalid(self):
        o=Regeneration(diamond())
        with self.assertRaises(ValueError): o.report(0,failed=[(1,2),(4,1)])
        self.assertEqual(o.quarantined,frozenset())
        self.assertEqual(o.revision,0)
    def test_stale(self):
        o=Regeneration(diamond())
        o.tick()
        with self.assertRaises(ValueError): o.report(0,failed=[(1,2)])
    def test_no_expansion(self):
        o=Regeneration(diamond())
        with self.assertRaises(ValueError): o.report(0,restored=[(4,1)])
    def test_contradiction(self):
        o=Regeneration(diamond())
        with self.assertRaises(ValueError): o.report(0,failed=[(1,2)],restored=[(1,2)])
    def test_balanced_with_fault(self):
        o=Regeneration(diamond())
        o.live()
        o.report(o.revision,failed=[(1,2)])
        self.assertEqual(o.health()["status"],"balanced")
        self.assertEqual(o.health()["quarantined"],((1,2),))
    def test_redundant(self):
        o=Regeneration(diamond())
        o.report(0,failed=[(1,2)])
        with self.assertRaises(ValueError): o.report(1,failed=[(1,2)])
        self.assertEqual(o.revision,1)

if __name__ == "__main__": unittest.main()
