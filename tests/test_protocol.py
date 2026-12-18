import unittest

from protocol import BROADCAST, decode_reply, decode_request, encode_reply, encode_request


class ProtocolTest(unittest.TestCase):
    def test_request_roundtrip(self):
        request = decode_request(encode_request(7, 2, "status", ["Rex", 80, 100, "Treffer! -20"]))
        self.assertEqual(request.seq, 7)
        self.assertEqual(request.command, "status")
        self.assertEqual(request.args, ["Rex", "80", "100", "Treffer! -20"])
        self.assertTrue(request.is_addressed_to(2))
        self.assertFalse(request.is_addressed_to(1))

    def test_broadcast_reaches_everyone(self):
        request = decode_request(encode_request(1, BROADCAST, "end", []))
        self.assertTrue(request.is_addressed_to(1))
        self.assertTrue(request.is_addressed_to(3))

    def test_separator_in_content_does_not_break_format(self):
        request = decode_request(encode_request(1, 1, "status", ["a;b", 1, 2, "x"]))
        self.assertEqual(request.args, ["a,b", "1", "2", "x"])

    def test_empty_trailing_argument_is_kept(self):
        request = decode_request(encode_request(1, 1, "status", ["Rex", 1, 2, ""]))
        self.assertEqual(len(request.args), 4)

    def test_reply_roundtrip(self):
        reply = decode_reply(encode_reply(5, 1, "ok"))
        self.assertEqual((reply.seq, reply.slot, reply.value), (5, "1", "ok"))

    def test_garbage_is_rejected(self):
        for garbage in (None, "", "hallo", "x;1;ping", "1;2"):
            self.assertIsNone(decode_request(garbage))
            self.assertIsNone(decode_reply(garbage))


if __name__ == "__main__":
    unittest.main()
