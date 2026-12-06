# pylint: disable=invalid-name
from __future__ import annotations
import json
from unittest import TestCase, main

from power_grid.connections import Connections
from power_grid.factories import create_game_adapter
from power_grid.interfaces import (
    InterfaceAuctionPowerPlants,
    InterfacePowerPlantMarketPhases,
    InterfaceTownsPhases,
)
from power_grid.resource_pool import ResourcePool
from power_grid.simple_types import (
    PhaseStatus,
    PlayerColor,
    PowerPlant,
    PowerPlantNumber,
    RequestError,
    Resource,
    SerializedGameState,
)


class StubTowns(InterfaceTownsPhases):
    """Minimal Towns stand-in (red class) using real Connections."""

    def __init__(self, connections: Connections) -> None:
        self._connections = connections
        self._houses: dict[PlayerColor, list[str]] = {}
        self.step: int = 1

    def buy_houses(
        self, player: PlayerColor, town_names: list[str], max_money: int
    ) -> int | RequestError:
        existing = self._houses.get(player, [])
        connecting = (
            0
            if not existing
            else self._connections.calculate_connecting_cost(existing, town_names)
        )
        total = connecting + 10 * len(town_names)
        if total > max_money:
            return RequestError("Not enough money")
        self._houses[player] = existing + list(town_names)
        return total

    def get_number_of_houses(self, player: PlayerColor) -> int:
        return len(self._houses.get(player, []))

    def get_max_number_of_houses(self) -> int:
        return max((len(v) for v in self._houses.values()), default=0)

    def start_step2(self) -> None:
        self.step = 2

    def start_step3(self) -> None:
        self.step = 3


class StubPowerPlantMarket(InterfacePowerPlantMarketPhases):
    def __init__(self) -> None:
        self.prepared: int = 0

    def prepare_next_turn(self) -> None:
        self.prepared += 1

    def is_step3_start(self) -> bool:
        return False

    def start_step2(self) -> None:
        pass

    def start_step3(self) -> None:
        pass


class StubAuction(InterfaceAuctionPowerPlants):
    """Ends auction immediately once the test grants plants via boards."""

    def start_phase(self, player_order: list[PlayerColor]) -> None:
        pass

    def select_power_plant_to_bid(
        self, player: PlayerColor, ppn: PowerPlantNumber, first_bid: int
    ) -> PhaseStatus | RequestError:
        return PhaseStatus.PhaseEnds

    def do_not_want_power_plant(self, player: PlayerColor) -> PhaseStatus | RequestError:
        return PhaseStatus.PhaseEnds

    def bid_for_current_power_plant(
        self, player: PlayerColor, bid: int
    ) -> PhaseStatus | RequestError:
        return PhaseStatus.PhaseContinues

    def do_not_bid_for_current_power_plant(
        self, player: PlayerColor
    ) -> PhaseStatus | RequestError:
        return PhaseStatus.PhaseContinues

    def remove_power_plant(
        self, player: PlayerColor, ppn: PowerPlantNumber, resources: list[Resource]
    ) -> PhaseStatus | RequestError:
        return PhaseStatus.PhaseContinues

    def get_state(self) -> str:
        return json.dumps({"phase": "Auction"})


class TestFactoriesBlueIntegration(TestCase):
    def test_create_game_adapter_runs_a_full_turn(self) -> None:
        connections = Connections([("Berlin", "Hamburg", 5)])
        towns = StubTowns(connections)
        pp_market = StubPowerPlantMarket()
        auction = StubAuction()
        catalog = {
            3: PowerPlant(PowerPlantNumber(3), [Resource.OIL], 2, 1),
            4: PowerPlant(PowerPlantNumber(4), [Resource.COAL], 2, 1),
        }
        refill = {
            step: {r: 1 for r in Resource}
            for step in (1, 2, 3)
        }
        pool = ResourcePool()
        adapter = create_game_adapter(
            players=[PlayerColor.RED, PlayerColor.BLUE],
            towns=towns,
            power_plant_market=pp_market,
            auction=auction,
            power_plant_catalog=catalog,
            starting_resources=[Resource.COAL] * 12 + [Resource.OIL] * 12,
            refilling_pattern=refill,
            resource_pool=pool,
        )

        # Auction ends -> BuyResources starts in reverse order (BLUE, RED)
        res = adapter.do_not_want_power_plant(0)
        self.assertIsInstance(res, SerializedGameState)
        assert isinstance(res, SerializedGameState)
        self.assertEqual(json.loads(res.state)["currentPlayer"], "BLUE")

        # Both pass buying resources -> BuyHouses starts (BLUE, RED)
        self.assertIsInstance(adapter.buy_resources(1, ""), SerializedGameState)
        res = adapter.buy_resources(0, "")
        assert isinstance(res, SerializedGameState)
        self.assertEqual(json.loads(res.state)["phase"], "BuyHouses")

        # BLUE builds Berlin, RED builds nothing -> Bureaucracy
        self.assertIsInstance(adapter.buy_houses(1, ["Berlin"]), SerializedGameState)
        res = adapter.buy_houses(0, [])
        assert isinstance(res, SerializedGameState)
        self.assertEqual(json.loads(res.state)["phase"], "Bureaucracy")

        # Both power 0 towns -> markets refill & prepare next turn -> Auction
        self.assertIsInstance(adapter.use_power_plants(0, [], ""), SerializedGameState)
        res = adapter.use_power_plants(1, [], "")
        assert isinstance(res, SerializedGameState)
        self.assertEqual(json.loads(res.state)["phase"], "Auction")
        self.assertEqual(pp_market.prepared, 1)


if __name__ == "__main__":
    main()
