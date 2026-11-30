# pylint: disable=invalid-name, duplicate-code
from __future__ import annotations
from typing import Mapping
from unittest import TestCase, main

from power_grid.game_controller import GameController
from power_grid.phase_interfaces import (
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

    def gameResult(self, poweredTowns: Mapping[PlayerColor, int]) -> list[PlayerColor]:
        self.last_powered = dict(poweredTowns)
        return sorted(poweredTowns.keys(), key=lambda p: -poweredTowns[p])


class FakeAuction(InterfaceAuctionPowerPlants):
    def __init__(self) -> None:
        self.started_with: list[list[PlayerColor]] = []
        self.next_status: PhaseStatus | RequestError = PhaseStatus.PhaseContinues
        self.calls: list[str] = []

    def startPhase(self, playerOrder: list[PlayerColor]) -> None:
        self.started_with.append(list(playerOrder))

    def selectPowerPlantToBid(
        self, player: PlayerColor, ppn: PowerPlantNumber, firstBid: int
    ) -> PhaseStatus | RequestError:
        self.calls.append(f"select:{player.name}:{ppn.number}:{firstBid}")
        return self.next_status

    def doNotWantPowerPlant(self, player: PlayerColor) -> PhaseStatus | RequestError:
        self.calls.append(f"pass:{player.name}")
        return self.next_status

    def bidForCurrentPowerPlant(
        self, player: PlayerColor, bid: int
    ) -> PhaseStatus | RequestError:
        self.calls.append(f"bid:{player.name}:{bid}")
        return self.next_status

    def doNotBidForCurrentPowerPlant(
        self, player: PlayerColor
    ) -> PhaseStatus | RequestError:
        self.calls.append(f"fold:{player.name}")
        return self.next_status

    def removePowerPlant(
        self, player: PlayerColor, ppn: PowerPlantNumber, resources: list[Resource]
    ) -> PhaseStatus | RequestError:
        self.calls.append(f"remove:{player.name}:{ppn.number}:{len(resources)}")
        return self.next_status

    def getState(self) -> str:
        return "auction_state"


class FakeBuyingResources(InterfaceBuyingResources):
    def __init__(self) -> None:
        self.started_with: list[list[PlayerColor]] = []
        self.next_status: PhaseStatus | RequestError = PhaseStatus.PhaseContinues

    def startPhase(self, playerOrder: list[PlayerColor]) -> None:
        self.started_with.append(list(playerOrder))

    def buyResources(
        self, player: PlayerColor, resources: list[Resource]
    ) -> PhaseStatus | RequestError:
        return self.next_status

    def getState(self) -> str:
        return "resources_state"


class FakeBuildingHouses(InterfaceBuildingHouses):
    def __init__(self) -> None:
        self.started_with: list[list[PlayerColor]] = []
        self.next_status: PhaseStatus | RequestError = PhaseStatus.PhaseContinues

    def startPhase(self, playerOrder: list[PlayerColor]) -> None:
        self.started_with.append(list(playerOrder))

    def buyHouses(
        self, player: PlayerColor, townNames: list[str]
    ) -> PhaseStatus | RequestError:
        return self.next_status

    def getState(self) -> str:
        return "houses_state"


class FakeBureaucracy(InterfaceBureaucracy):
    def __init__(self) -> None:
        self.started_with: list[list[PlayerColor]] = []
        self.next_status: PhaseStatus | RequestError = PhaseStatus.PhaseContinues
        self.powered: dict[PlayerColor, int] = {RED: 2, BLUE: 5}

    def startPhase(self, playerOrder: list[PlayerColor]) -> None:
        self.started_with.append(list(playerOrder))

    def usePowerPlants(
        self,
        player: PlayerColor,
        ppns: list[PowerPlantNumber],
        resourcesToBurn: list[Resource],
    ) -> PhaseStatus | RequestError:
        return self.next_status

    def getPoweredTowns(self) -> dict[PlayerColor, int]:
        return dict(self.powered)

    def getState(self) -> str:
        return "bureaucracy_state"


class FakeStepChecker(InterfaceCheckAndBumpStep):
    def __init__(self) -> None:
        self.step2_checks: int = 0
        self.step3_checks: int = 0

    def getStep(self) -> int:
        return 1

    def checkAndBumpToStep2(self) -> bool:
        self.step2_checks += 1
        return False

    def checkAndBumpToStep3(self) -> bool:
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
        self.assertEqual(self.controller.getState(), "auction_state")
        self.assertIsInstance(self.controller.buyResources(RED, []), RequestError)
        self.assertIsInstance(self.controller.buyHouses(RED, []), RequestError)
        self.assertIsInstance(self.controller.usePowerPlants(RED, [], []), RequestError)

        self.auction.next_status = RequestError("bad bid")
        self.assertEqual(
            self.controller.bidForCurrentPowerPlant(RED, 5),
            RequestError("bad bid"),
        )
        self.assertEqual(self.controller.getState(), "auction_state")

    def test_full_turn_and_second_turn_order(self) -> None:
        # Turn 1 Auction: forwards all auction methods, ends -> reorders + step 3 check
        self.assertIsNone(
            self.controller.selectPowerPlantToBid(RED, PowerPlantNumber(3), 3)
        )
        self.assertIsNone(self.controller.bidForCurrentPowerPlant(BLUE, 4))
        self.assertIsNone(self.controller.doNotBidForCurrentPowerPlant(RED))
        self.assertIsNone(
            self.controller.removePowerPlant(BLUE, PowerPlantNumber(1), [Resource.COAL])
        )
        self.auction.next_status = PhaseStatus.PhaseEnds
        self.assertIsNone(self.controller.doNotWantPowerPlant(BLUE))

        self.assertEqual(self.order.reorder_calls, 2)
        self.assertEqual(self.steps.step3_checks, 1)
        self.assertEqual(self.buying.started_with, [[BLUE, RED]])
        self.assertEqual(self.controller.getState(), "resources_state")

        # Turn 1 BuyResources -> BuyHouses
        self.buying.next_status = PhaseStatus.PhaseEnds
        self.assertIsNone(self.controller.buyResources(RED, []))
        self.assertEqual(self.building.started_with, [[BLUE, RED]])
        self.assertEqual(self.controller.getState(), "houses_state")

        # Turn 1 BuyHouses -> step 2 check -> Bureaucracy
        self.building.next_status = PhaseStatus.PhaseEnds
        self.assertIsNone(self.controller.buyHouses(RED, ["Berlin"]))
        self.assertEqual(self.steps.step2_checks, 1)
        self.assertEqual(self.bureaucracy.started_with, [[BLUE, RED]])
        self.assertEqual(self.controller.getState(), "bureaucracy_state")

        # Turn 1 Bureaucracy -> step 3 check -> reorder -> Turn 2 Auction
        self.bureaucracy.next_status = PhaseStatus.PhaseEnds
        self.assertIsNone(self.controller.usePowerPlants(RED, [], []))
        self.assertEqual(self.steps.step3_checks, 2)
        self.assertEqual(self.order.reorder_calls, 3)
        self.assertEqual(self.auction.started_with[-1], [RED, BLUE])
        self.assertEqual(self.controller.getState(), "auction_state")

        # Turn 2 Auction ends -> does NOT reorder again before BuyResources
        self.assertIsNone(self.controller.doNotWantPowerPlant(RED))
        self.assertEqual(self.order.reorder_calls, 3)

    def test_game_end(self) -> None:
        self.auction.next_status = PhaseStatus.PhaseEnds
        self.controller.doNotWantPowerPlant(RED)
        self.buying.next_status = PhaseStatus.PhaseEnds
        self.controller.buyResources(RED, [])
        self.building.next_status = PhaseStatus.PhaseEnds
        self.controller.buyHouses(RED, [])

        self.bureaucracy.next_status = PhaseStatus.GameEnds
        self.assertIsNone(self.controller.usePowerPlants(RED, [], []))
        self.assertEqual(self.controller.getState(), "BLUE,RED")
        self.assertEqual(self.order.last_powered, {RED: 2, BLUE: 5})
        self.assertIsInstance(self.controller.doNotWantPowerPlant(RED), RequestError)


if __name__ == "__main__":
    main()
