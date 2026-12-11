import unittest
from genesis import Organism, Transformation

class Tests(unittest.TestCase):
    def test_goal(self):
        o = Organism((0,), [lambda s: 0 <= s[0] <= 3], [Transformation('grow', lambda s: (s[0]+1,))])
        self.assertEqual(o.live(lambda s: s == (3,))['status'], 'fulfilled')
        self.assertEqual(o.state, (3,))
    def test_unreachable(self):
        o = Organism((0,), [lambda s: s == (0,)], [Transformation('invalid', lambda s: (1,))])
        self.assertEqual(o.live(lambda s: s == (1,))['status'], 'unreachable')
        self.assertEqual(o.state, (0,))
    def test_budget(self):
        o = Organism((0,), [], [Transformation('grow', lambda s: (s[0]+1,))])
        self.assertEqual(o.live(lambda s: s == (10,), 2)['status'], 'budget_exhausted')
        self.assertEqual(o.state, (0,))
    def test_fault(self):
        o = Organism((0,), [], [Transformation('broken', lambda s: 1/0), Transformation('grow', lambda s: (1,))])
        result = o.live(lambda s: s == (1,))
        self.assertEqual(result['status'], 'fulfilled')
        self.assertEqual(result['faults'], [('broken', 'ZeroDivisionError')])
if __name__ == '__main__': unittest.main()
