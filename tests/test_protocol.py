import json
import unittest

from protocol import ALL, decode_reply, decode_request, encode_reply, encode_request


class ProtocolTest(unittest.TestCase):
    def test_request_roundtrip(self):
        text = encode_request(4711, 7, 2, "status", ["Rex", 80, 100, "Treffer! -20"])
        request = decode_request(text)
        self.assertEqual(request.session, 4711)
        self.assertEqual(request.seq, 7)
        self.assertEqual(request.command, "status")
        self.assertEqual(request.args, ["Rex", 80, 100, "Treffer! -20"])
        self.assertTrue(request.is_addressed_to(2))
        self.assertFalse(request.is_addressed_to(1))

    def test_request_is_valid_json(self):
        data = json.loads(encode_request(1, 2, 3, "ping", []))
        self.assertEqual(data["receiver"], 3)
        self.assertEqual(data["args"], [])

    def test_broadcast_reaches_everyone(self):
        request = decode_request(encode_request(1, 1, ALL, "end", []))
        self.assertTrue(request.is_addressed_to(1))
        self.assertTrue(request.is_addressed_to(3))

    def test_special_characters_survive(self):
        text = 'Treffer; "Rex" -20 \u00e4'
        request = decode_request(encode_request(1, 1, 1, "status", [text]))
        self.assertEqual(request.args, [text])

    def test_booleans_and_numbers_keep_their_type(self):
        request = decode_request(encode_request(1, 1, 1, "result", [True]))
        self.assertIs(request.args[0], True)

    def test_reply_roundtrip(self):
        reply = decode_reply(encode_reply(4711, 5, 1, "ok"))
        self.assertEqual((reply.session, reply.seq, reply.sender, reply.value), (4711, 5, 1, "ok"))

    def test_reply_can_carry_a_number(self):
        self.assertEqual(decode_reply(encode_reply(1, 1, 1, 2)).value, 2)

    def test_garbage_is_rejected(self):
        broken = (None, "", "hallo", "[1, 2]", "{}", '{"seq": 1}', "{kaputt")
        for garbage in broken:
            self.assertIsNone(decode_request(garbage))
            self.assertIsNone(decode_reply(garbage))

    def test_request_with_non_list_args_is_rejected(self):
        text = json.dumps({"session": 1, "seq": 1, "receiver": 1, "command": "x", "args": "oops"})
        self.assertIsNone(decode_request(text))


if __name__ == "__main__":
    unittest.main()
