from power_grid.simple_types import PlayerColor

class PlayerMoney:
    _color: PlayerColor
    _currentMoney: int

    PAYMENT_SUMMARY_CARD: tuple[int, ...] = (10, 22, 33, 44, 54, 64, 73,
                                        82, 90, 98, 105, 112, 118, 124,
                                        129, 134, 138, 142, 145, 148, 150) # TODO: move it someplace else

    def __init__(self, color: PlayerColor):
        self._color = color
        self._currentMoney = 50

    def outstanding_money(self) -> int:
        return self._currentMoney

    def has_enough_money(self, amount: int) -> bool:
        return self._currentMoney >= amount

    def receive_money(self, number_of_towns: int) -> None:
        assert 0 <= number_of_towns <= 20
        self._currentMoney += self.PAYMENT_SUMMARY_CARD[number_of_towns]

    def spend_money(self, amount: int) -> None:
        assert self.has_enough_money(amount)
        self._currentMoney -= amount