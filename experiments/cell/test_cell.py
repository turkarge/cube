import unittest
from cell import Cell, Edge, Genome, Organism

def sample():
    return Genome((Cell(1,8,4,8,0),Cell(2,0,4,8,0)),1,(Edge(1,2,1),))

class CellTests(unittest.TestCase):
    def test_roundtrip(self):
        g=sample()
        self.assertEqual(Genome.decode(g.encode()),g)
        self.assertEqual(len(g.encode()),51)
    def test_life(self):
        o=Organism(sample())
        for i in range(4):
            before=o.potential()
            self.assertTrue(o.tick())
            self.assertEqual(sum(o.state.values()),8)
            self.assertLess(o.potential(),before)
        self.assertEqual(o.live(0),("fulfilled",0))
    def test_budget(self):
        o=Organism(sample())
        self.assertEqual(o.live(2),("budget_exhausted",2))
        self.assertEqual(o.live(2),("fulfilled",2))
    def test_blocked(self):
        g=sample()
        self.assertEqual(Organism(Genome(g.cells,1,())).live(),("blocked",0))
    def test_malformed(self):
        raw=sample().encode()
        for invalid in (raw[:-1],raw+b"x",b"BAD!"+raw[4:],raw[:4]+b"\x02"+raw[5:]):
            with self.assertRaises(ValueError): Genome.decode(invalid)
    def test_pool(self):
        with self.assertRaises(ValueError):
            Genome((Cell(1,4,4,8,0),Cell(2,4,4,8,1)),2,(Edge(1,2,1),)).encode()
    def test_conservation(self):
        with self.assertRaises(ValueError):
            Genome((Cell(1,8,4,8,0),),1,()).encode()
    def test_canonical(self):
        g=sample()
        with self.assertRaises(ValueError): Genome(g.cells[::-1],1,g.edges).encode()
    def test_snapshot(self):
        o=Organism(sample())
        o.state[1]=999
        self.assertEqual(o.state[1],8)

if __name__ == "__main__": unittest.main()
