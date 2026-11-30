import json
import unittest
from typing import Sequence

from power_grid.interfaces import InterfaceResourcePoolResourceMarket
from power_grid.player_board_facade import PlayerBoardFacade
from power_grid.resource_market import ResourceMarket
from power_grid.simple_types import (
    PlayerColor,
    PowerPlant,
    PowerPlantNumber,
    Resource,
    RequestError,
)


class EmptyPool(InterfaceResourcePoolResourceMarket):
    def can_take_resources_from_storage_space(self, resources: Sequence[Resource]) -> bool:
        return False

    def get_from_storage_space(self, resources: Sequence[Resource]) -> None:
        raise AssertionError("Storage should not be needed in this test")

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
        market = ResourceMarket(
            EmptyPool(),
            [Resource.COAL] * 24,
            refill,
        )
        plant = PowerPlant(PowerPlantNumber(5), [Resource.COAL], 2, 3)
        self.facade = PlayerBoardFacade(
            PlayerColor.RED,
            market,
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
        self.assertIsNone(self.facade.remove_power_plant(PowerPlantNumber(5), []))

    def test_buy_resources(self) -> None:
        self.assertTrue(self.facade.receive_power_plant(PowerPlantNumber(5), 0))
        self.assertIsNone(self.facade.buy_resources([Resource.COAL, Resource.COAL]))
        self.assertEqual(self.facade.outstanding_money(), 48)
        self.assertEqual(self.facade.number_of_connectable_cities(), 3)

    def test_unknown_plant_and_wrong_player(self) -> None:
        self.assertFalse(self.facade.receive_power_plant(PowerPlantNumber(99), 1))
        result = self.facade.use_power_plants(
            PlayerColor.BLUE, [PowerPlantNumber(5)], []
        )
        self.assertIsInstance(result, RequestError)

    def test_state_is_json(self) -> None:
        state = json.loads(self.facade.state())
        self.assertEqual(state["player"], "RED")
        self.assertEqual(state["money"], 50)


if __name__ == "__main__":
    unittest.main()
