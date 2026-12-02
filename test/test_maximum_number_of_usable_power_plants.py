import unittest

from power_grid.simple_types import Resource, PowerPlant, PowerPlantNumber
from power_grid.maximum_number_of_usable_power_plants import MaximumNumberOfUsablePowerPlants


class TestMaximumNumberOfUsablePowerPlants(unittest.TestCase):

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

        self.plants: list[PowerPlant] = [
            self.coal_plant,
            self.hybrid_plant
        ]

    def test_all_plants(self) -> None:
        result: int = MaximumNumberOfUsablePowerPlants.number_of_suppliable_towns(
            [Resource.COAL] * 4,
            self.plants
        )

        self.assertEqual(result, 7)

    def test_best_combination(self) -> None:
        result: int = MaximumNumberOfUsablePowerPlants.number_of_suppliable_towns(
            [Resource.COAL] * 2,
            self.plants
        )

        self.assertEqual(result, 4)

    def test_not_enough_resources(self) -> None:
        result: int = MaximumNumberOfUsablePowerPlants.number_of_suppliable_towns(
            [Resource.COAL],
            self.plants
        )

        self.assertEqual(result, 0)

    def test_empty(self) -> None:
        result: int = MaximumNumberOfUsablePowerPlants.number_of_suppliable_towns(
            [],
            []
        )

        self.assertEqual(result, 0)