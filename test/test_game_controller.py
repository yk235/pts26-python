# pylint: disable=invalid-name, duplicate-code
from __future__ import annotations
from typing import Mapping
from unittest import TestCase, main

from power_grid.game_controller import GameController
from power_grid.interfaces import (
    InterfaceAuctionPowerPlants,
    InterfaceBuildingHouses,
    InterfaceBureaucracy,
    InterfaceBuyingResources,
    InterfaceCheckAndBumpStep,
    InterfaceDeterminePlayerOrder,
)
from power_grid.simple_types import (
    PhaseStatus,
    PlayerColor,
    PowerPlantNumber,
    RequestError,
    Resource,
)

RED = PlayerColor.RED
BLUE = PlayerColor.BLUE


class FakeOrder(InterfaceDeterminePlayerOrder):
    def __init__(self, initial: list[PlayerColor]) -> None:
        self.orders: list[list[PlayerColor]] = [initial]
        self.reorder_calls: int = 0
        self.last_powered: Mapping[PlayerColor, int] | None = None

    def reorder(self) -> list[PlayerColor]:
        idx = min(self.reorder_calls, len(self.orders) - 1)
        self.reorder_calls += 1
        return list(self.orders[idx])

    def game_result(self, powered_towns: Mapping[PlayerColor, int]) -> list[PlayerColor]:
        self.last_powered = dict(powered_towns)
        return sorted(powered_towns.keys(), key=lambda p: -powered_towns[p])


class FakeAuction(InterfaceAuctionPowerPlants):
    def __init__(self) -> None:
        self.started_with: list[list[PlayerColor]] = []
        self.next_status: PhaseStatus | RequestError = PhaseStatus.PhaseContinues
        self.calls: list[str] = []

    def start_phase(self, player_order: list[PlayerColor]) -> None:
        self.started_with.append(list(player_order))

    def select_power_plant_to_bid(
        self, player: PlayerColor, ppn: PowerPlantNumber, first_bid: int
    ) -> PhaseStatus | RequestError:
        self.calls.append(f"select:{player.name}:{ppn.number}:{first_bid}")
        return self.next_status

    def do_not_want_power_plant(self, player: PlayerColor) -> PhaseStatus | RequestError:
        self.calls.append(f"pass:{player.name}")
        return self.next_status

    def bid_for_current_power_plant(
        self, player: PlayerColor, bid: int
    ) -> PhaseStatus | RequestError:
        self.calls.append(f"bid:{player.name}:{bid}")
        return self.next_status

    def do_not_bid_for_current_power_plant(
        self, player: PlayerColor
    ) -> PhaseStatus | RequestError:
        self.calls.append(f"fold:{player.name}")
        return self.next_status

    def remove_power_plant(
        self, player: PlayerColor, ppn: PowerPlantNumber, resources: list[Resource]
    ) -> PhaseStatus | RequestError:
        self.calls.append(f"remove:{player.name}:{ppn.number}:{len(resources)}")
        return self.next_status

    def get_state(self) -> str:
        return "auction_state"


class FakeBuyingResources(InterfaceBuyingResources):
    def __init__(self) -> None:
        self.started_with: list[list[PlayerColor]] = []
        self.next_status: PhaseStatus | RequestError = PhaseStatus.PhaseContinues

    def start_phase(self, player_order: list[PlayerColor]) -> None:
        self.started_with.append(list(player_order))

    def buy_resources(
        self, player: PlayerColor, resources: list[Resource]
    ) -> PhaseStatus | RequestError:
        return self.next_status

    def get_state(self) -> str:
        return "resources_state"


class FakeBuildingHouses(InterfaceBuildingHouses):
    def __init__(self) -> None:
        self.started_with: list[list[PlayerColor]] = []
        self.next_status: PhaseStatus | RequestError = PhaseStatus.PhaseContinues

    def start_phase(self, player_order: list[PlayerColor]) -> None:
        self.started_with.append(list(player_order))

    def buy_houses(
        self, player: PlayerColor, town_names: list[str]
    ) -> PhaseStatus | RequestError:
        return self.next_status

    def get_state(self) -> str:
        return "houses_state"


class FakeBureaucracy(InterfaceBureaucracy):
    def __init__(self) -> None:
        self.started_with: list[list[PlayerColor]] = []
        self.next_status: PhaseStatus | RequestError = PhaseStatus.PhaseContinues
        self.powered: dict[PlayerColor, int] = {RED: 2, BLUE: 5}

    def start_phase(self, player_order: list[PlayerColor]) -> None:
        self.started_with.append(list(player_order))

    def use_power_plants(
        self,
        player: PlayerColor,
        ppns: list[PowerPlantNumber],
        resources_to_burn: list[Resource],
    ) -> PhaseStatus | RequestError:
        return self.next_status

    def get_powered_towns(self) -> dict[PlayerColor, int]:
        return dict(self.powered)

    def get_state(self) -> str:
        return "bureaucracy_state"


class FakeStepChecker(InterfaceCheckAndBumpStep):
    def __init__(self) -> None:
        self.step2_checks: int = 0
        self.step3_checks: int = 0

    def get_step(self) -> int:
        return 1

    def check_and_bump_to_step2(self) -> bool:
        self.step2_checks += 1
        return False

    def check_and_bump_to_step3(self) -> bool:
        self.step3_checks += 1
        return False


class TestGameController(TestCase):
    def setUp(self) -> None:
        self.order = FakeOrder([RED, BLUE])
        self.order.orders.append([BLUE, RED])
        self.order.orders.append([RED, BLUE])
        self.auction = FakeAuction()
        self.buying = FakeBuyingResources()
        self.building = FakeBuildingHouses()
        self.bureaucracy = FakeBureaucracy()
        self.steps = FakeStepChecker()
        self.controller = GameController(
            self.order,
            self.auction,
            self.buying,
            self.building,
            self.bureaucracy,
            self.steps,
        )

    def test_wrong_phase_and_error_forwarding(self) -> None:
        self.assertEqual(self.controller.get_state(), "auction_state")
        self.assertIsInstance(self.controller.buy_resources(RED, []), RequestError)
        self.assertIsInstance(self.controller.buy_houses(RED, []), RequestError)
        self.assertIsInstance(self.controller.use_power_plants(RED, [], []), RequestError)

        self.auction.next_status = RequestError("bad bid")
        self.assertEqual(
            self.controller.bid_for_current_power_plant(RED, 5),
            RequestError("bad bid"),
        )
        self.assertEqual(self.controller.get_state(), "auction_state")

    def test_full_turn_and_second_turn_order(self) -> None:
        # Turn 1 Auction: forwards all auction methods, ends -> reorders + step 3 check
        self.assertIsNone(
            self.controller.select_power_plant_to_bid(RED, PowerPlantNumber(3), 3)
        )
        self.assertIsNone(self.controller.bid_for_current_power_plant(BLUE, 4))
        self.assertIsNone(self.controller.do_not_bid_for_current_power_plant(RED))
        self.assertIsNone(
            self.controller.remove_power_plant(BLUE, PowerPlantNumber(1), [Resource.COAL])
        )
        self.auction.next_status = PhaseStatus.PhaseEnds
        self.assertIsNone(self.controller.do_not_want_power_plant(BLUE))

        self.assertEqual(self.order.reorder_calls, 2)
        self.assertEqual(self.steps.step3_checks, 1)
        self.assertEqual(self.buying.started_with, [[BLUE, RED]])
        self.assertEqual(self.controller.get_state(), "resources_state")

        # Turn 1 BuyResources -> BuyHouses
        self.buying.next_status = PhaseStatus.PhaseEnds
        self.assertIsNone(self.controller.buy_resources(RED, []))
        self.assertEqual(self.building.started_with, [[BLUE, RED]])
        self.assertEqual(self.controller.get_state(), "houses_state")

        # Turn 1 BuyHouses -> step 2 check -> Bureaucracy
        self.building.next_status = PhaseStatus.PhaseEnds
        self.assertIsNone(self.controller.buy_houses(RED, ["Berlin"]))
        self.assertEqual(self.steps.step2_checks, 1)
        self.assertEqual(self.bureaucracy.started_with, [[BLUE, RED]])
        self.assertEqual(self.controller.get_state(), "bureaucracy_state")

        # Turn 1 Bureaucracy -> step 3 check -> reorder -> Turn 2 Auction
        self.bureaucracy.next_status = PhaseStatus.PhaseEnds
        self.assertIsNone(self.controller.use_power_plants(RED, [], []))
        self.assertEqual(self.steps.step3_checks, 2)
        self.assertEqual(self.order.reorder_calls, 3)
        self.assertEqual(self.auction.started_with[-1], [RED, BLUE])
        self.assertEqual(self.controller.get_state(), "auction_state")

        # Turn 2 Auction ends -> does NOT reorder again before BuyResources
        self.assertIsNone(self.controller.do_not_want_power_plant(RED))
        self.assertEqual(self.order.reorder_calls, 3)

    def test_game_end(self) -> None:
        self.auction.next_status = PhaseStatus.PhaseEnds
        self.controller.do_not_want_power_plant(RED)
        self.buying.next_status = PhaseStatus.PhaseEnds
        self.controller.buy_resources(RED, [])
        self.building.next_status = PhaseStatus.PhaseEnds
        self.controller.buy_houses(RED, [])

        self.bureaucracy.next_status = PhaseStatus.GameEnds
        self.assertIsNone(self.controller.use_power_plants(RED, [], []))
        self.assertEqual(self.controller.get_state(), "BLUE,RED")
        self.assertEqual(self.order.last_powered, {RED: 2, BLUE: 5})
        self.assertIsInstance(self.controller.do_not_want_power_plant(RED), RequestError)


if __name__ == "__main__":
    main()
