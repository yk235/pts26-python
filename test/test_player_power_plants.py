import unittest

from power_grid.player_power_plants import PlayerPowerPlants
from power_grid.player_resources import PlayerResources
from power_grid.resource_pool import ResourcePool
from power_grid.simple_types import (
    PowerPlant,
    PowerPlantNumber,
    RequestError,
    Resource,
)


class TestPlayerPowerPlants(unittest.TestCase):

    def setUp(self) -> None:
        self.player: PlayerPowerPlants = PlayerPowerPlants()

        self.coal_plant: PowerPlant = PowerPlant(
            PowerPlantNumber(5),
            [Resource.COAL],
            2,
            3,
        )

        self.hybrid_plant: PowerPlant = PowerPlant(
            PowerPlantNumber(10),
            [Resource.COAL, Resource.OIL],
            2,
            4,
        )

    def test_receive_power_plant(self) -> None:
        self.assertTrue(
            self.player.receive_power_plant(self.coal_plant)
        )
        self.assertEqual(len(self.player.power_plants), 1)

    def test_plant_limit(self) -> None:
        player: PlayerPowerPlants = PlayerPowerPlants(1)

        self.assertTrue(
            player.receive_power_plant(self.coal_plant)
        )
        self.assertFalse(
            player.receive_power_plant(self.hybrid_plant)
        )

    def test_best_power_plant(self) -> None:
        self.assertEqual(self.player.best_power_plant(), PowerPlantNumber(0))
        self.player.receive_power_plant(self.coal_plant)
        self.player.receive_power_plant(self.hybrid_plant)
        self.assertEqual(
            self.player.best_power_plant(),
            PowerPlantNumber(10),
        )

    def test_remove_power_plant(self) -> None:
        self.player.receive_power_plant(self.coal_plant)

        result: RequestError | None = self.player.remove_power_plant(
            PowerPlantNumber(5),
            [],
        )
        self.assertIsNone(result)
        self.assertEqual(len(self.player.power_plants), 0)

    def test_remove_with_not_enough_storage(self) -> None:
        self.player.receive_power_plant(self.coal_plant)

        result: RequestError | None = self.player.remove_power_plant(
            PowerPlantNumber(5),
            [Resource.COAL],
        )
        self.assertIsInstance(result, RequestError)
        self.assertEqual(len(self.player.power_plants), 1)

    def test_can_store_resources(self) -> None:
        self.player.receive_power_plant(self.coal_plant)

        self.assertTrue(
            self.player.can_store_resources([Resource.COAL] * 4)
        )
        self.assertFalse(
            self.player.can_store_resources([Resource.COAL] * 5)
        )

    def test_number_of_connectable_cities(self) -> None:
        self.player.receive_power_plant(self.coal_plant)
        self.player.receive_power_plant(self.hybrid_plant)

        self.assertEqual(
            self.player.number_of_connectable_cities([Resource.COAL] * 2),
            4,
        )

    def test_use_power_plant(self) -> None:
        self.player.receive_power_plant(self.coal_plant)

        result: int | RequestError = self.player.use_power_plant(
            [PowerPlantNumber(5)],
            [Resource.COAL] * 2,
        )
        self.assertEqual(result, 3)

    def test_use_with_not_enough_resources(self) -> None:
        self.player.receive_power_plant(self.coal_plant)

        result: int | RequestError = self.player.use_power_plant(
            [PowerPlantNumber(5)],
            [Resource.COAL],
        )
        self.assertIsInstance(result, RequestError)

    def test_use_unknown_power_plant(self) -> None:
        result: int | RequestError = self.player.use_power_plant(
            [PowerPlantNumber(99)],
            [],
        )
        self.assertIsInstance(result, RequestError)

    def test_player_resources_integration(self) -> None:
        self.player.receive_power_plant(self.coal_plant)

        pool: ResourcePool = ResourcePool()
        resources: PlayerResources = PlayerResources(self.player, pool)

        self.assertIsNone(
            resources.buy_resources([Resource.COAL] * 4)
        )
        self.assertEqual(
            resources.number_of_connectable_cities(),
            3,
        )
        self.assertEqual(
            resources.use_power_plant(
                [PowerPlantNumber(5)],
                [Resource.COAL] * 2,
            ),
            3,
        )
        self.assertIsInstance(
            resources.buy_resources([Resource.COAL] * 3),
            RequestError,
        )
