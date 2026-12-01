from __future__ import annotations
import json
from unittest import TestCase, main
from power_grid.simple_types import (
    PlayerColor, PhaseStatus, PowerPlantNumber, RequestError, Resource)
from power_grid.interfaces import (
    InterfacePlayerBoardPhases, InterfaceTownsPhases,
    InterfaceResourceMarketPhases, InterfacePowerPlantMarketPhases)
from power_grid.game_phases import (
    DeterminePlayerOrder, BuyingResources, BuildingHouses, Bureaucracy,
    CheckAndBumpStep)

RED = PlayerColor.RED
BLUE = PlayerColor.BLUE
GREEN = PlayerColor.GREEN


class FakePlayerBoard(InterfacePlayerBoardPhases):
    def __init__(self, money: int = 50, best: int | None = None,
                 capacity: int = 100, supplied: int | RequestError = 0,
                 resource_price: int | None = 5) -> None:
        self.money = money
        self.best = best
        self.capacity = capacity
        self.supplied = supplied
        self.resource_price = resource_price
        self.resources: list[Resource] = []
        self.received: list[int] = []

    def best_power_plant_number(self) -> PowerPlantNumber | None:
        return None if self.best is None else PowerPlantNumber(self.best)

    def outstanding_money(self) -> int:
        return self.money

    def has_enough_money(self, amount: int) -> bool:
        return self.money >= amount

    def spend_money(self, amount: int) -> None:
        assert self.money >= amount
        self.money -= amount

    def receive_money(self, number_of_towns: int) -> None:
        assert 0 <= number_of_towns <= 20
        self.received.append(number_of_towns)

    def buy_resources(self, resources: list[Resource]) -> RequestError | None:
        if self.resource_price is None:
            return RequestError("unavailable")
        price = self.resource_price * len(resources)
        if self.money < price:
            return RequestError("not enough money")
        if len(self.resources) + len(resources) > self.capacity:
            return RequestError("full")
        self.money -= price
        self.resources += resources
        return None

    def use_power_plants(self, player: PlayerColor, ppns: list[PowerPlantNumber],
                         resources_to_burn: list[Resource]) -> int | RequestError:
        return self.supplied


class FakeTowns(InterfaceTownsPhases):
    def __init__(self, houses: dict[PlayerColor, int] | None = None,
                 price: int | RequestError = 0) -> None:
        self.houses = {} if houses is None else houses
        self.price = price
        self.step = 1

    def buy_houses(self, player: PlayerColor, town_names: list[str],
                   max_money: int) -> int | RequestError:
        if isinstance(self.price, RequestError):
            return self.price
        if self.price > max_money:
            return RequestError("too expensive")
        self.houses[player] = self.houses.get(player, 0) + len(town_names)
        return self.price

    def get_number_of_houses(self, player: PlayerColor) -> int:
        return self.houses.get(player, 0)

    def get_max_number_of_houses(self) -> int:
        return max(self.houses.values(), default=0)

    def start_step2(self) -> None:
        self.step = 2

    def start_step3(self) -> None:
        self.step = 3


class FakeResourceMarket(InterfaceResourceMarketPhases):
    def __init__(self, price: int | None = 10) -> None:
        self.price = price
        self.taken: list[Resource] = []
        self.refilled = 0
        self.step = 1

    def get_price(self, desired: list[Resource]) -> int | None:
        return self.price

    def take_resources(self, resources: list[Resource]) -> None:
        self.taken += resources

    def refill(self) -> None:
        self.refilled += 1

    def start_step2(self) -> None:
        self.step = 2

    def start_step3(self) -> None:
        self.step = 3


class FakePowerPlantMarket(InterfacePowerPlantMarketPhases):
    def __init__(self) -> None:
        self.step3 = False
        self.prepared = 0
        self.started2 = False
        self.started3 = False

    def prepare_next_turn(self) -> None:
        self.prepared += 1

    def is_step3_start(self) -> bool:
        return self.step3

    def start_step2(self) -> None:
        self.started2 = True

    def start_step3(self) -> None:
        self.started3 = True


class TestDeterminePlayerOrder(TestCase):
    def test_reorder_by_houses_then_power_plant(self) -> None:
        players = {RED: FakePlayerBoard(best=10), BLUE: FakePlayerBoard(best=20),
                   GREEN: FakePlayerBoard(best=5)}
        towns = FakeTowns({RED: 3, BLUE: 3, GREEN: 4})
        self.assertEqual(DeterminePlayerOrder(players, towns).reorder(),
                         [GREEN, BLUE, RED])

    def test_reorder_without_power_plants(self) -> None:
        players = {RED: FakePlayerBoard(), BLUE: FakePlayerBoard(best=3)}
        self.assertEqual(DeterminePlayerOrder(players, FakeTowns()).reorder(),
                         [BLUE, RED])

    def test_game_result(self) -> None:
        players = {RED: FakePlayerBoard(money=10), BLUE: FakePlayerBoard(money=20),
                   GREEN: FakePlayerBoard(money=20)}
        towns = FakeTowns({RED: 15, BLUE: 14, GREEN: 15})
        result = DeterminePlayerOrder(players, towns).game_result(
            {RED: 15, BLUE: 14, GREEN: 14})
        self.assertEqual(result, [RED, GREEN, BLUE])


class TestBuyingResources(TestCase):
    def setUp(self) -> None:
        self.red = FakePlayerBoard(money=50, capacity=3, resource_price=5)
        self.blue = FakePlayerBoard(money=4, resource_price=5)
        self.phase = BuyingResources({RED: self.red, BLUE: self.blue})
        self.phase.start_phase([RED, BLUE])

    def test_reverse_order_and_end(self) -> None:
        self.assertIsInstance(self.phase.buy_resources(RED, []), RequestError)
        self.assertEqual(self.phase.buy_resources(BLUE, []),
                         PhaseStatus.PhaseContinues)
        coal = [Resource.COAL, Resource.COAL]
        self.assertEqual(self.phase.buy_resources(RED, coal), PhaseStatus.PhaseEnds)
        self.assertEqual(self.red.money, 40)
        self.assertEqual(self.red.resources, coal)
        self.assertIsInstance(self.phase.buy_resources(RED, []), RequestError)

    def test_errors_do_not_advance_turn(self) -> None:
        self.assertIsInstance(
            self.phase.buy_resources(BLUE, [Resource.OIL]), RequestError)
        self.phase.buy_resources(BLUE, [])
        self.assertIsInstance(
            self.phase.buy_resources(RED, 4 * [Resource.OIL]), RequestError)
        self.red.resource_price = None
        self.assertIsInstance(
            self.phase.buy_resources(RED, [Resource.OIL]), RequestError)
        self.assertEqual((self.red.money, self.blue.money), (50, 4))
        self.assertEqual(json.loads(self.phase.get_state())["currentPlayer"], "RED")


class TestBuildingHouses(TestCase):
    def test_build(self) -> None:
        red, blue = FakePlayerBoard(money=30), FakePlayerBoard(money=30)
        towns = FakeTowns(price=25)
        phase = BuildingHouses({RED: red, BLUE: blue}, towns)
        phase.start_phase([RED, BLUE])
        self.assertIsInstance(phase.buy_houses(RED, ["Praha"]), RequestError)
        self.assertEqual(phase.buy_houses(BLUE, ["Praha", "Brno"]),
                         PhaseStatus.PhaseContinues)
        self.assertEqual(blue.money, 5)
        self.assertEqual(towns.get_number_of_houses(BLUE), 2)
        towns.price = RequestError("town is full")
        self.assertIsInstance(phase.buy_houses(RED, ["Brno"]), RequestError)
        self.assertEqual(phase.buy_houses(RED, []), PhaseStatus.PhaseEnds)
        self.assertEqual(red.money, 30)


class TestBureaucracy(TestCase):
    def setUp(self) -> None:
        self.red = FakePlayerBoard(supplied=5)
        self.blue = FakePlayerBoard(supplied=RequestError("bad resources"))
        self.towns = FakeTowns({RED: 3, BLUE: 4})
        self.market = FakeResourceMarket()
        self.pp_market = FakePowerPlantMarket()
        self.phase = Bureaucracy({RED: self.red, BLUE: self.blue}, self.towns,
                                 self.market, self.pp_market)
        self.phase.start_phase([RED, BLUE])

    def test_phase_ends(self) -> None:
        ppn = [PowerPlantNumber(10)]
        self.assertEqual(self.phase.use_power_plants(RED, ppn, [Resource.COAL]),
                         PhaseStatus.PhaseContinues)
        self.assertEqual(self.red.received, [3])  # capped by houses
        self.assertIsInstance(self.phase.use_power_plants(RED, [], []), RequestError)
        self.assertIsInstance(
            self.phase.use_power_plants(BLUE, ppn, [Resource.OIL]), RequestError)
        self.assertIsInstance(
            self.phase.use_power_plants(BLUE, [], [Resource.OIL]), RequestError)
        self.assertEqual(self.phase.use_power_plants(BLUE, [], []),
                         PhaseStatus.PhaseEnds)
        self.assertEqual(self.blue.received, [0])
        self.assertEqual((self.market.refilled, self.pp_market.prepared), (1, 1))
        self.assertEqual(self.phase.get_powered_towns(), {RED: 3, BLUE: 0})

    def test_game_ends_and_21_houses_capped_payment(self) -> None:
        self.red.supplied = 21
        self.towns.houses[RED] = 21
        self.phase.use_power_plants(BLUE, [], [])
        self.assertEqual(
            self.phase.use_power_plants(RED, [PowerPlantNumber(3)], []),
            PhaseStatus.GameEnds,
        )
        self.assertEqual(self.red.received, [20])
        self.assertEqual(self.phase.get_powered_towns()[RED], 21)


class TestCheckAndBumpStep(TestCase):
    def test_steps(self) -> None:
        towns = FakeTowns({RED: 6})
        market = FakeResourceMarket()
        pp_market = FakePowerPlantMarket()
        step = CheckAndBumpStep(towns, market, pp_market, step2_houses=7)
        self.assertFalse(step.check_and_bump_to_step2())
        self.assertFalse(step.check_and_bump_to_step3())
        towns.houses[RED] = 7
        self.assertTrue(step.check_and_bump_to_step2())
        self.assertEqual((step.get_step(), towns.step, market.step), (2, 2, 2))
        self.assertTrue(pp_market.started2)
        self.assertFalse(step.check_and_bump_to_step2())
        pp_market.step3 = True
        self.assertTrue(step.check_and_bump_to_step3())
        self.assertEqual((step.get_step(), towns.step, market.step), (3, 3, 3))
        self.assertTrue(pp_market.started3)
        self.assertFalse(step.check_and_bump_to_step3())
        self.assertFalse(step.check_and_bump_to_step2())


if __name__ == "__main__":
    main()
