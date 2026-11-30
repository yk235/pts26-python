import unittest

from power_grid.simple_types import Resource, PowerPlant, PowerPlantNumber
from power_grid.store_resources import StoreResources




class TestStoreResources(unittest.TestCase):

    def setUp(self) -> None:
        self.coal_plant: PowerPlant = PowerPlant(
            PowerPlantNumber(5),
            [Resource.COAL],
            2,
            3
        )

        self.hybrid_plant: PowerPlant = PowerPlant(
            PowerPlantNumber(10),
            [Resource.COAL, Resource.OIL],
            2,
            4
        )

    def test_enough_space(self) -> None:
        self.assertTrue(
            StoreResources.can_store_resources(
                [Resource.COAL] * 4,
                [self.coal_plant]
            )
        )

    def test_not_enough_space(self) -> None:
        self.assertFalse(
            StoreResources.can_store_resources(
                [Resource.COAL] * 5,
                [self.coal_plant]
            )
        )

    def test_wrong_resource(self) -> None:
        self.assertFalse(
            StoreResources.can_store_resources(
                [Resource.OIL],
                [self.coal_plant]
            )
        )

    def test_hybrid_plants(self) -> None:
        resources: list[Resource] = [Resource.COAL] * 4 + [Resource.OIL] * 4

        self.assertTrue(
            StoreResources.can_store_resources(
                resources,
                [self.hybrid_plant, self.coal_plant]
            )
        )

    def test_empty(self) -> None:
        self.assertTrue(
            StoreResources.can_store_resources([], [])
        )