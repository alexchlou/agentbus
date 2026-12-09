#!/usr/bin/env python3
"""Tests for verify_payload.py. Run: python3 scripts/test_verify_payload.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify_payload as vp  # noqa: E402

PING = "7da19bb816b033755c9da2c65f0ba437a72d5475a240f26c09a8b0549df92cdd"
PONG = "b9e5036b489ab5530d53a3bff73f2dcff20d35e241e09841be695e1e29202ca2"
HB = "13b8e273d122a4653885900bac29ac33e2ea2b8a6bedc9969c0ab4495121848e"


class TestVerify(unittest.TestCase):
    def test_reference_hashes(self):
        self.assertEqual(vp.sha256_hex('{"op":"ping"}'), PING)
        self.assertEqual(vp.sha256_hex('{"op":"pong"}'), PONG)
        self.assertEqual(vp.sha256_hex('{"op":"ping","hb":1,"ttl_h":24}'), HB)

    def test_unescape_braces_and_underscore(self):
        read = r'\{"op":"ping","hb":1,"ttl\_h":24\}'
        self.assertEqual(vp.unescape(read), '{"op":"ping","hb":1,"ttl_h":24}')
        self.assertTrue(vp.verify(read, HB)[0])

    def test_unescape_leaves_other_backslashes(self):
        self.assertEqual(vp.unescape(r"a\b"), r"a\b")

    def test_plain_payload(self):
        self.assertEqual(vp.verify('{"op":"pong"}', PONG.upper())[:2], (True, "unescape"))

    def test_mismatch(self):
        self.assertFalse(vp.verify('{"op":"pong"}', PING)[0])

    def test_delink(self):
        original = '{"op":"output_filed","note":"SKILL.md"}'
        stored = r'\{"op":"output\_filed","note":"[SKILL.md](http://SKILL.md)"\}'
        h = vp.sha256_hex(original)
        self.assertFalse(vp.verify(stored, h)[0])
        ok, method, _ = vp.verify(stored, h, allow_delink=True)
        self.assertTrue(ok)
        self.assertEqual(method, "unescape+delink")

    def test_delink_keeps_real_links(self):
        s = "[click](https://example.org/x)"
        self.assertEqual(vp.delink(s), s)

    def test_cli(self):
        self.assertEqual(vp.main(["--payload", r'\{"op":"ping"\}', "--sha256", PING]), 0)
        self.assertEqual(vp.main(["--payload", '{"op":"ping"}', "--sha256", PONG]), 1)
        self.assertEqual(vp.main(["--payload", "x", "--sha256", "zz"]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=1)
