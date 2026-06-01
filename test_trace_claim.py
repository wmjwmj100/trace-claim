#!/usr/bin/env python3
"""Tests for trace_claim -- evidence chain tracker."""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trace_claim


class TestTraceClaim(unittest.TestCase):
    """Test core claim and evidence operations."""

    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
        self.tmp.write("{}")
        self.tmp.close()
        trace_claim._claims = {}
        trace_claim._evidences = {}
        trace_claim._loaded = False
        trace_claim.init(self.tmp.name)

    def tearDown(self):
        os.unlink(self.tmp.name)

    def test_register_claim(self):
        cid = trace_claim.register_claim("TanWei", "test claim", ["test"])
        self.assertIsNotNone(cid)
        self.assertTrue(cid.startswith("c-"))
        claim = trace_claim.get_claim(cid)
        self.assertEqual(claim["author"], "TanWei")
        self.assertEqual(claim["text"], "test claim")
        self.assertEqual(claim["status"], "claimed")
        self.assertEqual(claim["tags"], ["test"])

    def test_register_claim_no_tags(self):
        cid = trace_claim.register_claim("A", "no tags")
        self.assertEqual(trace_claim.get_claim(cid)["tags"], [])

    def test_register_claim_persists(self):
        cid = trace_claim.register_claim("T", "persist test")
        with open(self.tmp.name) as f:
            data = json.load(f)
        self.assertIn(cid, data["claims"])

    def test_update_status(self):
        cid = trace_claim.register_claim("T", "status test")
        self.assertTrue(trace_claim.update_status(cid, "verified"))
        self.assertEqual(trace_claim.get_claim(cid)["status"], "verified")

    def test_update_status_nonexistent(self):
        self.assertFalse(trace_claim.update_status("c-99999", "verified"))

    def test_update_status_all(self):
        cid = trace_claim.register_claim("T", "all statuses")
        for s in ("verified", "disputed", "withdrawn", "claimed"):
            self.assertTrue(trace_claim.update_status(cid, s))
            self.assertEqual(trace_claim.get_claim(cid)["status"], s)

    def test_add_evidence(self):
        cid = trace_claim.register_claim("T", "has evidence")
        eid = trace_claim.add_evidence(cid, "src", "file", "data")
        self.assertIsNotNone(eid)
        self.assertTrue(eid.startswith("e-"))

    def test_add_evidence_nonexistent(self):
        self.assertIsNone(trace_claim.add_evidence("c-99999", "s", "f", "c"))

    def test_add_evidence_with_provider(self):
        cid = trace_claim.register_claim("T", "provider test")
        trace_claim.add_evidence(cid, "src", "file", "c", provided_by="Fang")
        self.assertEqual(trace_claim.get_evidences(cid)[0]["provided_by"], "Fang")

    def test_add_evidence_all_types(self):
        cid = trace_claim.register_claim("T", "all types")
        for st in ("observation", "file", "reference", "test_result"):
            self.assertIsNotNone(trace_claim.add_evidence(cid, st, st, st))
        self.assertEqual(len(trace_claim.get_evidences(cid)), 4)

    def test_trace_nonexistent(self):
        self.assertIsNone(trace_claim.get_trace("c-99999"))

    def test_trace_no_evidence(self):
        cid = trace_claim.register_claim("T", "no ev")
        r = trace_claim.get_trace(cid)
        self.assertEqual(r["evidence_count"], 0)
        self.assertIn("no_evidence", r["verdict"])

    def test_trace_multiple(self):
        cid = trace_claim.register_claim("T", "multi")
        trace_claim.add_evidence(cid, "log", "observation", "x")
        trace_claim.add_evidence(cid, "test", "test_result", "y")
        r = trace_claim.get_trace(cid)
        self.assertEqual(r["evidence_count"], 2)
        self.assertIn("multiple_sources", r["verdict"])

    def test_trace_single_file(self):
        cid = trace_claim.register_claim("T", "file ev")
        trace_claim.add_evidence(cid, "doc.md", "file", "content")
        self.assertIn("has_documentation", trace_claim.get_trace(cid)["verdict"])

    def test_trace_single_observation(self):
        cid = trace_claim.register_claim("T", "obs ev")
        trace_claim.add_evidence(cid, "saw", "observation", "x")
        self.assertIn("single_source", trace_claim.get_trace(cid)["verdict"])

    def test_list_all(self):
        for i in range(3):
            trace_claim.register_claim(f"A{i}", f"c{i}")
        self.assertEqual(len(trace_claim.list_claims()), 3)

    def test_list_filter_status(self):
        cid = trace_claim.register_claim("T", "filter")
        trace_claim.update_status(cid, "verified")
        trace_claim.register_claim("T", "new")
        self.assertEqual(len(trace_claim.list_claims(status="verified")), 1)
        self.assertEqual(len(trace_claim.list_claims(status="claimed")), 1)

    def test_list_filter_tag(self):
        trace_claim.register_claim("T", "exp", ["experiment"])
        trace_claim.register_claim("T", "obs", ["observation"])
        trace_claim.register_claim("T", "gen")
        self.assertEqual(len(trace_claim.list_claims(tag="experiment")), 1)
        self.assertEqual(len(trace_claim.list_claims(tag="observation")), 1)
        self.assertEqual(len(trace_claim.list_claims(tag="nonexistent")), 0)

    def test_summary_empty(self):
        s = trace_claim.summary()
        self.assertEqual(s["total_claims"], 0)
        self.assertEqual(s["total_evidences"], 0)

    def test_summary_with_data(self):
        c1 = trace_claim.register_claim("A", "x")
        trace_claim.register_claim("B", "y")
        trace_claim.update_status(c1, "verified")
        s = trace_claim.summary()
        self.assertEqual(s["total_claims"], 2)
        self.assertEqual(s["by_status"].get("verified"), 1)
        self.assertEqual(s["by_status"].get("claimed"), 1)

    def test_reload_from_disk(self):
        cid = trace_claim.register_claim("T", "disk reload")
        trace_claim._loaded = False
        trace_claim._claims = {}
        trace_claim._evidences = {}
        trace_claim.init(self.tmp.name)
        self.assertEqual(trace_claim.get_claim(cid)["text"], "disk reload")


if __name__ == "__main__":
    unittest.main()
