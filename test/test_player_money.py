import unittest
from power_grid.player_money import PlayerMoney
from power_grid.simple_types import PlayerColor

if __name__ == "__main__":
    unittest.main()

class TestPlayerMoney(unittest.TestCase):
    def setUp(self) -> None:
        self.money = PlayerMoney(PlayerColor.RED)

    def test_init(self) -> None:
        self.assertEqual(self.money._currentMoney, 50)
        self.assertEqual(self.money._color, PlayerColor.RED)

    def test_has_enough(self) -> None:
        self.assertTrue(self.money.has_enough_money(0))
        self.assertTrue(self.money.has_enough_money(25))
        self.assertTrue(self.money.has_enough_money(50))
        self.assertFalse(self.money.has_enough_money(51))
        self.assertFalse(self.money.has_enough_money(60))

    def test_receive_money(self) -> None:
        self.money.receive_money(0)
        self.assertEqual(self.money._currentMoney, 60)

        self.money.receive_money(10)
        self.assertEqual(self.money._currentMoney, 165)

        with self.assertRaises(AssertionError):
            self.money.receive_money(-1)
        self.assertEqual(self.money._currentMoney, 165)

        with self.assertRaises(AssertionError):
            self.money.receive_money(21)
        self.assertEqual(self.money._currentMoney, 165)

    def test_spend_money(self) -> None:
        self.money.spend_money(0)
        self.assertEqual(self.money._currentMoney, 50)

        self.money.spend_money(15)
        self.assertEqual(self.money._currentMoney, 35)

        with self.assertRaises(AssertionError):
            self.money.spend_money(36)
        self.assertEqual(self.money._currentMoney, 35)
