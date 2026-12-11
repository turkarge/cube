import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from morphology import Morphology, MAGIC

class MorphologyTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.path=Path(t.name)/"db.kupn"
        self.db=Morphology(self.path)
    def put(self,key,attrs):
        t=self.db.begin(); t.put(key,attrs); return t.commit()
    def test_binary_reopen(self):
        self.put("x",{"name":"KÜP","v":42,"ok":True,"none":None})
        self.assertTrue(self.path.read_bytes().startswith(MAGIC))
        self.assertEqual(Morphology(self.path).get("x"),self.db.get("x"))
    def test_append_only(self):
        self.put("x",{"blob":"a"*5000})
        before=self.path.read_bytes()
        self.put("y",{"v":1})
        after=self.path.read_bytes()
        self.assertTrue(after.startswith(before))
        self.assertLess(len(after)-len(before),100)
    def test_index_types(self):
        self.put("x",{"v":1}); self.put("y",{"v":True})
        self.assertEqual(self.db.find("v",1),("x",))
        self.assertEqual(self.db.find("v",True),("y",))
        self.put("x",{"v":True})
        self.assertEqual(self.db.find("v",1),())
        self.assertEqual(Morphology(self.path).find("v",True),("x","y"))
    def test_edges(self):
        t=self.db.begin(); t.put("a",{}); t.put("b",{}); t.link("a","owns","b"); t.commit()
        self.assertEqual(Morphology(self.path).outgoing("a"),(("a","owns","b"),))
        t=self.db.begin(); t.delete("b"); t.commit()
        self.assertEqual(Morphology(self.path).outgoing("a"),())
    def test_torn_tail(self):
        self.put("a",{"v":1}); good=self.path.read_bytes()
        self.put("b",{"v":2}); full=self.path.read_bytes()
        for cut in (len(good)+2,len(full)-1):
            self.path.write_bytes(full[:cut])
            o=Morphology(self.path)
            self.assertEqual(o.revision,1)
            self.assertEqual(self.path.read_bytes(),good)
    def test_corrupt_frame(self):
        self.put("a",{"v":1}); raw=self.path.read_bytes()
        self.path.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
        with self.assertRaises(ValueError): Morphology(self.path)
    def test_rollback(self):
        before=self.path.read_bytes()
        t=self.db.begin(); t.put("a",{}); t.rollback()
        self.assertEqual(self.path.read_bytes(),before)
    def test_uncertain_commit(self):
        t=self.db.begin(); t.put("a",{})
        with patch("morphology.os.fsync",side_effect=OSError("fault")):
            with self.assertRaises(OSError): t.commit()
        with self.assertRaises(RuntimeError): self.db.begin()
        self.assertIn(Morphology(self.path).revision,(0,1))
    def test_empty_transaction(self):
        self.db.begin().commit()
        self.assertEqual(Morphology(self.path).revision,1)

if __name__=="__main__": unittest.main()
