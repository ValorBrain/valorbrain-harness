import unittest

from api.server import route


class RouteTest(unittest.TestCase):
    def test_orders(self):
        self.assertEqual(route("/orders"), (200, []))

    def test_unknown(self):
        self.assertEqual(route("/nope")[0], 404)
