import unittest
from power_grid.connections import Connections

class TestConnections(unittest.TestCase):
    def setUp(self) -> None:
        self.connection_manager: Connections = Connections([
            ("a", "b", 3),
            ("a", "i", 10),
            ("b", "c", 2),
            ("b", "d", 5),
            ("c", "g", 5),
            ("d", "f", 7),
            ("e", "f", 4),
            ("f", "i", 4),
            ("g", "h", 1),
            ("d", "h", 12)
        ])
        self.disconnected_connection_manager = Connections([
            ("a", "b", 3),
            ("a", "i", 10),
            ("c", "g", 5),
            ("e", "f", 4),
            ("f", "i", 4),
            ("g", "h", 1),
            ("d", "h", 12)
        ])
        self.empty = Connections([])

    def test_valid_inputs(self) -> None:
        self.assertEqual(self.connection_manager.calculate_connecting_cost(["b"], ["i"]), 13)

        self.assertEqual(self.connection_manager.calculate_connecting_cost(["a", "d"], ["i"]), 10)

        self.assertEqual(self.connection_manager.calculate_connecting_cost(["c"], ["i", "a"]), 15)

        self.assertEqual(self.connection_manager.calculate_connecting_cost(["g"], ["d", "h"]), 13)

        self.assertEqual(self.connection_manager.calculate_connecting_cost(["a"], ["c", "i"]), 15)

        self.assertEqual(self.connection_manager.calculate_connecting_cost(["i"], ["a", "b"]), 13)


    def test_invalid_inputs(self) -> None:

        # maybe 0, which isn't technically wrong
        self.assertEqual(self.connection_manager.calculate_connecting_cost([], []), 0)
        self.assertEqual(self.connection_manager.calculate_connecting_cost(["a"], []), 0)

        # unknown yet
        self.assertEqual(self.connection_manager.calculate_connecting_cost([], ["a"]), Connections.UNAFFORDABLE)

        self.assertEqual(self.connection_manager.calculate_connecting_cost(["1"], []), Connections.UNAFFORDABLE)
        self.assertEqual(self.connection_manager.calculate_connecting_cost([], ["1"]), Connections.UNAFFORDABLE)
        self.assertEqual(self.connection_manager.calculate_connecting_cost(["1"], ["1"]), Connections.UNAFFORDABLE)

        # duplicates
        self.assertEqual(self.connection_manager.calculate_connecting_cost(["a"], ["b", "b"]),3)
        self.assertEqual(self.connection_manager.calculate_connecting_cost(["a", "a"], ["b"]),3)

    def test_overlapping_inputs(self) -> None:
        self.assertEqual(self.connection_manager.calculate_connecting_cost(["a", "b"], ["a", "b"]), 0)

        self.assertEqual(self.connection_manager.calculate_connecting_cost(["a", "b"], ["a"]), 0)

        self.assertEqual(self.connection_manager.calculate_connecting_cost(["a"], ["a", "b"]), 3)

    def test_disconnected(self) -> None:
        self.assertEqual(self.disconnected_connection_manager.calculate_connecting_cost(["a"], ["h"]), Connections.UNAFFORDABLE)

        self.assertEqual(self.disconnected_connection_manager.calculate_connecting_cost(["a"], ["h", "i"]), Connections.UNAFFORDABLE)

        self.assertEqual(self.disconnected_connection_manager.calculate_connecting_cost(["a"], ["i", "h"]), Connections.UNAFFORDABLE)

        self.assertEqual(self.disconnected_connection_manager.calculate_connecting_cost(["a", "g"], ["h", "i"]), 11)

    def test_empty(self) -> None:
        self.assertEqual(self.empty.calculate_connecting_cost([], []), 0)

if __name__ == "__main__":
    unittest.main()