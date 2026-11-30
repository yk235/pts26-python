import json
import unittest
from typing import Sequence

from power_grid.interfaces import InterfaceResourcePoolResourceMarket
from power_grid.player_board_facade import PlayerBoardFacade
from power_grid.resource_market import ResourceMarket
from power_grid.resource_pool import ResourcePool
from power_grid.simple_types import (
    PlayerColor,
    PowerPlant,
    PowerPlantNumber,
    RequestError,
    Resource,
)


class EmptyPool(InterfaceResourcePoolResourceMarket):
    def can_take_resources_from_storage_space(self, resources: Sequence[Resource]) -> bool:
        return False

    def get_from_storage_space(self, resources: Sequence[Resource]) -> None:
        raise AssertionError("Storage should not be needed in this test")

    def put_resources(self, resources: Sequence[Resource]) -> None:
        pass

    def take_resources(self, resources: Sequence[Resource]) -> list[Resource]:
        return []

    def to_string(self) -> str:
        return "{}"


class TestPlayerBoardFacade(unittest.TestCase):
    def setUp(self) -> None:
        refill = {
            step: {
                Resource.COAL: 0,
                Resource.OIL: 0,
                Resource.GARBAGE: 0,
                Resource.URANIUM: 0,
            }
            for step in (1, 2, 3)
        }
        self.pool = ResourcePool()
        self.market = ResourceMarket(
            EmptyPool(),
            [Resource.COAL] * 24,
            refill,
        )
        plant = PowerPlant(PowerPlantNumber(5), [Resource.COAL], 2, 3)
        self.facade = PlayerBoardFacade(
            PlayerColor.RED,
            self.market,
            self.pool,
            {5: plant},
        )

    def test_initial_state(self) -> None:
        self.assertEqual(self.facade.outstanding_money(), 50)
        self.assertTrue(self.facade.has_enough_money(50))
        self.assertEqual(self.facade.best_power_plant_number(), PowerPlantNumber(0))

    def test_receive_plant_and_remove(self) -> None:
        self.assertTrue(self.facade.receive_power_plant(PowerPlantNumber(5), 10))
        self.assertEqual(self.facade.outstanding_money(), 40)
        self.assertEqual(self.facade.best_power_plant_number(), PowerPlantNumber(5))
        self.assertIsNone(self.facade.buy_resources([Resource.COAL, Resource.COAL]))
        self.assertIsNone(
            self.facade.remove_power_plant(
                PowerPlantNumber(5), [Resource.COAL, Resource.COAL]
            )
        )
        pool_state = json.loads(self.pool.to_string())
        self.assertEqual(pool_state["coal"], 26)

    def test_buy_and_use_resources(self) -> None:
        self.assertTrue(self.facade.receive_power_plant(PowerPlantNumber(5), 0))
        self.assertIsNone(self.facade.buy_resources([Resource.COAL, Resource.COAL]))
        self.assertEqual(self.facade.outstanding_money(), 48)
        self.assertEqual(self.facade.number_of_connectable_cities(), 3)
        self.assertEqual(
            self.facade.use_power_plants(
                PlayerColor.RED,
                [PowerPlantNumber(5)],
                [Resource.COAL, Resource.COAL],
            ),
            3,
        )
        self.facade.receive_money(3)
        self.assertEqual(self.facade.outstanding_money(), 48 + 44)
        pool_state = json.loads(self.pool.to_string())
        self.assertEqual(pool_state["coal"], 26)

    def test_errors_and_wrong_player(self) -> None:
        self.assertFalse(self.facade.receive_power_plant(PowerPlantNumber(99), 1))
        self.assertFalse(self.facade.receive_power_plant(PowerPlantNumber(5), -1))
        self.assertFalse(self.facade.receive_power_plant(PowerPlantNumber(5), 51))
        self.assertEqual(self.facade.outstanding_money(), 50)
        self.assertIsInstance(
            self.facade.buy_resources([Resource.OIL]), RequestError
        )
        self.assertIsInstance(
            self.facade.buy_resources([Resource.COAL]), RequestError
        )
        self.assertEqual(self.facade.outstanding_money(), 50)
        result = self.facade.use_power_plants(
            PlayerColor.BLUE, [PowerPlantNumber(5)], []
        )
        self.assertIsInstance(result, RequestError)

    def test_exceeding_plant_limit_and_over_capacity_keeps_market_intact(self) -> None:
        plant10 = PowerPlant(PowerPlantNumber(10), [Resource.OIL], 1, 2)
        limited = PlayerBoardFacade(
            PlayerColor.GREEN,
            self.market,
            self.pool,
            {
                5: PowerPlant(PowerPlantNumber(5), [Resource.COAL], 2, 3),
                10: plant10,
            },
            plant_limit=1,
        )
        self.assertTrue(limited.receive_power_plant(PowerPlantNumber(5), 5))
        self.assertFalse(limited.receive_power_plant(PowerPlantNumber(10), 10))
        self.assertEqual(limited.outstanding_money(), 35)
        self.assertEqual(limited.best_power_plant_number(), PowerPlantNumber(10))

        # Buying more coal than plant 5 + 10 can store (4) fails atomically
        self.assertIsInstance(
            limited.buy_resources([Resource.COAL] * 5), RequestError
        )
        self.assertEqual(limited.outstanding_money(), 35)
        self.assertEqual(json.loads(self.market.to_string())["coal"], 24)

    def test_buy_power_plants_and_state_json(self) -> None:
        self.assertIsInstance(
            self.facade.buy_power_plants([PowerPlantNumber(99)], []),
            RequestError,
        )
        self.assertIsNone(self.facade.buy_power_plants([PowerPlantNumber(5)], []))
        state = json.loads(self.facade.state())
        self.assertEqual(state["player"], "RED")
        self.assertEqual(state["money"], 50)
        self.assertEqual(len(state["powerPlants"]), 1)


if __name__ == "__main__":
    unittest.main()
