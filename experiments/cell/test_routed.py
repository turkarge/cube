import unittest
from cell import Cell, Edge, Genome, Organism
from routed import Network, encode, decode

def chain():
    return Genome((Cell(1,8,4,8,0),Cell(2,0,0,0,0),Cell(3,0,4,8,0)),1,(Edge(1,2,3),Edge(2,3,2)))

class RoutedTests(unittest.TestCase):
    def test_relay(self):
        g=chain()
        self.assertEqual(Organism(g).live(),("blocked",0))
        o=Network(g)
        self.assertTrue(o.tick())
        self.assertEqual(o.last_route,((1,2,3),2))
        self.assertEqual(o.state,{1:6,2:0,3:2})
        self.assertEqual(o.live(),("fulfilled",1))
    def test_version(self):
        g=chain()
        self.assertEqual(decode(encode(g)),g)
        with self.assertRaises(ValueError): decode(g.encode())
        with self.assertRaises(ValueError): Genome.decode(encode(g))
    def test_directed(self):
        g=chain()
        o=Network(Genome(g.cells,1,(Edge(2,1,3),Edge(2,3,2))))
        self.assertEqual(o.live(),("blocked",0))
    def test_budget(self):
        o=Network(chain())
        self.assertEqual(o.live(1),("budget_exhausted",1))
        self.assertEqual(sum(o.state.values()),8)
        self.assertEqual(o.live(1),("fulfilled",1))
    def test_cycle(self):
        g=chain()
        o=Network(Genome(g.cells,1,(Edge(1,2,3),Edge(2,1,3),Edge(2,3,2))))
        self.assertEqual(o.live(),("fulfilled",2))
    def test_membrane(self):
        with self.assertRaises(ValueError):
            Network(Genome((Cell(1,1,1,1,0),Cell(2,1,1,1,1)),2,(Edge(1,2,1),)))
    def test_tie_break(self):
        g=Genome((Cell(1,4,0,4,0),Cell(2,0,0,0,0),Cell(3,0,0,0,0),Cell(4,0,4,4,0)),1,(Edge(1,2,4),Edge(1,3,4),Edge(2,4,4),Edge(3,4,4)))
        o=Network(g)
        self.assertTrue(o.tick())
        self.assertEqual(o.last_route,((1,2,4),4))

if __name__ == "__main__": unittest.main()
