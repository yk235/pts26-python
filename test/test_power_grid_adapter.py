# pylint: disable=invalid-name
from __future__ import annotations
from unittest import TestCase, main

from power_grid.interfaces import (
    InterfaceGameController,
    PowerGridRulesGameInterface,
)
from power_grid.power_grid_adapter import PowerGridGameAdapter
from power_grid.simple_types import (
    PlayerColor,
    PowerPlantNumber,
    RequestError,
    Resource,
    SerializedGameState,
)


class FakeGameController(InterfaceGameController):
    def __init__(self) -> None:
        self.calls: list[tuple[object, ...]] = []
        self.error: RequestError | None = None
        self.state: str = '{"ok": true}'

    def selectPowerPlantToBid(
        self, player: PlayerColor, ppn: PowerPlantNumber, firstBid: int
    ) -> RequestError | None:
        self.calls.append(("select", player, ppn, firstBid))
        return self.error

    def doNotWantPowerPlant(self, player: PlayerColor) -> RequestError | None:
        self.calls.append(("pass", player))
        return self.error

    def bidForCurrentPowerPlant(
        self, player: PlayerColor, bid: int
    ) -> RequestError | None:
        self.calls.append(("bid", player, bid))
        return self.error

    def doNotBidForCurrentPowerPlant(self, player: PlayerColor) -> RequestError | None:
        self.calls.append(("fold", player))
        return self.error

    def removePowerPlant(
        self, player: PlayerColor, ppn: PowerPlantNumber, resources: list[Resource]
    ) -> RequestError | None:
        self.calls.append(("remove", player, ppn, resources))
        return self.error

    def buyResources(
        self, player: PlayerColor, resources: list[Resource]
    ) -> RequestError | None:
        self.calls.append(("buy_resources", player, resources))
        return self.error

    def buyHouses(
        self, player: PlayerColor, townNames: list[str]
    ) -> RequestError | None:
        self.calls.append(("buy_houses", player, townNames))
        return self.error

    def usePowerPlants(
        self,
        player: PlayerColor,
        ppns: list[PowerPlantNumber],
        resourcesToBurn: list[Resource],
    ) -> RequestError | None:
        self.calls.append(("use_plants", player, ppns, resourcesToBurn))
        return self.error

    def getState(self) -> str:
        return self.state


class TestPowerGridGameAdapter(TestCase):
    def setUp(self) -> None:
        self.controller = FakeGameController()
        self.adapter: PowerGridRulesGameInterface = PowerGridGameAdapter(
            self.controller, [PlayerColor.RED, PlayerColor.BLUE]
        )

    def test_all_methods_translate_arguments(self) -> None:
        self.assertEqual(
            self.adapter.selectPowerPlantToBid(0, 7, 10),
            SerializedGameState('{"ok": true}'),
        )
        self.assertEqual(
            self.adapter.doNotWantPowerPlant(1),
            SerializedGameState('{"ok": true}'),
        )
        self.assertEqual(
            self.adapter.bidForCurrentPowerPlant(0, 11),
            SerializedGameState('{"ok": true}'),
        )
        self.assertEqual(
            self.adapter.doNotBidForCurrentPowerPlant(1),
            SerializedGameState('{"ok": true}'),
        )
        self.assertEqual(
            self.adapter.removePowerPlant(0, 3, "CO"),
            SerializedGameState('{"ok": true}'),
        )
        self.assertEqual(
            self.adapter.buyResources(1, "COGU"),
            SerializedGameState('{"ok": true}'),
        )
        self.assertEqual(
            self.adapter.buyHouses(0, ["Berlin", "Hamburg"]),
            SerializedGameState('{"ok": true}'),
        )
        self.assertEqual(
            self.adapter.usePowerPlants(1, [4, 10], "CC"),
            SerializedGameState('{"ok": true}'),
        )

        self.assertEqual(
            self.controller.calls,
            [
                ("select", PlayerColor.RED, PowerPlantNumber(7), 10),
                ("pass", PlayerColor.BLUE),
                ("bid", PlayerColor.RED, 11),
                ("fold", PlayerColor.BLUE),
                (
                    "remove",
                    PlayerColor.RED,
                    PowerPlantNumber(3),
                    [Resource.COAL, Resource.OIL],
                ),
                (
                    "buy_resources",
                    PlayerColor.BLUE,
                    [Resource.COAL, Resource.OIL, Resource.GARBAGE, Resource.URANIUM],
                ),
                ("buy_houses", PlayerColor.RED, ["Berlin", "Hamburg"]),
                (
                    "use_plants",
                    PlayerColor.BLUE,
                    [PowerPlantNumber(4), PowerPlantNumber(10)],
                    [Resource.COAL, Resource.COAL],
                ),
            ],
        )

    def test_invalid_inputs_and_controller_error(self) -> None:
        self.assertIsInstance(self.adapter.doNotWantPowerPlant(-1), RequestError)
        self.assertIsInstance(self.adapter.doNotWantPowerPlant(2), RequestError)
        self.assertIsInstance(self.adapter.buyResources(0, "CX"), RequestError)
        self.assertIsInstance(self.adapter.removePowerPlant(0, 3, "Z"), RequestError)
        self.assertIsInstance(self.adapter.usePowerPlants(0, [3], "?"), RequestError)
        self.assertEqual(self.controller.calls, [])

        self.controller.error = RequestError("nope")
        self.assertEqual(self.adapter.buyHouses(0, []), RequestError("nope"))


if __name__ == "__main__":
    main()
