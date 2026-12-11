import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from nexus import Nexus, decode, encode, DurabilityUncertain

class NexusTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"data.kupn"
        self.db=Nexus(self.path)

    def populate(self):
        t=self.db.begin()
        t.put("customer",{"name":"Ada"})
        t.put("order",{"total":42})
        t.link("customer","owns","order")
        return t.commit()

    def test_reopen(self):
        self.assertEqual(self.populate(),1)
        other=Nexus(self.path)
        self.assertEqual(other.get("order"),{"total":42})
        self.assertEqual(other.outgoing("customer"),(("customer","owns","order"),))
        self.assertEqual(other.revision,1)
    def test_rollback(self):
        t=self.db.begin()
        t.put("x",{"v":1})
        self.assertIsNone(self.db.get("x"))
        t.rollback()
        self.assertIsNone(Nexus(self.path).get("x"))
    def test_query(self):
        self.populate()
        self.assertEqual(self.db.find("total",42),("order",))
        self.assertEqual(self.db.find("total",True),())
    def test_delete(self):
        self.populate()
        t=self.db.begin()
        t.delete("order")
        t.commit()
        self.assertEqual(self.db.outgoing("customer"),())
    def test_dangling(self):
        t=self.db.begin()
        with self.assertRaises(ValueError): t.link("x","owns","y")
        t.rollback()
    def test_corruption(self):
        self.populate()
        raw=self.path.read_bytes()
        self.path.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
        with self.assertRaises(ValueError): Nexus(self.path)
    def test_replace_failure(self):
        self.populate()
        raw=self.path.read_bytes()
        t=self.db.begin()
        t.put("x",{"v":1})
        with patch("nexus.os.replace",side_effect=OSError("fault")):
            with self.assertRaises(OSError): t.commit()
        self.assertEqual(self.path.read_bytes(),raw)
        self.assertEqual(self.db.revision,1)
        self.assertIsNone(self.db.get("x"))
    def test_single_writer(self):
        t=self.db.begin()
        with self.assertRaises(RuntimeError): self.db.begin()
        t.rollback()
    def test_type(self):
        t=self.db.begin()
        with self.assertRaises(ValueError): t.put("x",{"v":1<<63})
        t.rollback()
    def test_snapshot(self):
        self.populate()
        self.db.get("order")["total"]=0
        self.assertEqual(self.db.get("order")["total"],42)
    def test_canonical(self):
        self.populate()
        self.assertEqual(encode(decode(self.path.read_bytes())),self.path.read_bytes())
    def test_unicode(self):
        t=self.db.begin()
        t.put("x",{"name":"KÜP"})
        t.commit()
        self.assertEqual(Nexus(self.path).get("x"),{"name":"KÜP"})

if __name__=="__main__": unittest.main()
