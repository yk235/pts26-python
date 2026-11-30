import unittest

from power_grid.simple_types import (
    Resource,
    PowerPlant,
    PowerPlantNumber,
    RequestError
)

from power_grid.use_power_plants import UsePowerPlants

class TestUsePowerPlants(unittest.TestCase):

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

        self.ecological_plant: PowerPlant = PowerPlant(
            PowerPlantNumber(13),
            [],
            0,
            1
        )

    def test_enough_resources(self) -> None:
        result: int | RequestError = UsePowerPlants.number_of_suppliable_towns(
            [Resource.COAL] * 2,
            [self.coal_plant]
        )

        self.assertEqual(result, 3)

    def test_not_enough_resources(self) -> None:
        result: int | RequestError = UsePowerPlants.number_of_suppliable_towns(
            [Resource.COAL],
            [self.coal_plant]
        )

        self.assertIsInstance(result, RequestError)

    def test_hybrid_plants(self) -> None:
        resources: list[Resource] = [Resource.COAL] * 2 + [Resource.OIL] * 2

        result: int | RequestError = UsePowerPlants.number_of_suppliable_towns(
            resources,
            [self.hybrid_plant, self.coal_plant]
        )

        self.assertEqual(result, 7)

    def test_ecological_plant(self) -> None:
        result: int | RequestError = UsePowerPlants.number_of_suppliable_towns(
            [],
            [self.ecological_plant]
        )

        self.assertEqual(result, 1)

    def test_empty(self) -> None:
        result: int | RequestError = UsePowerPlants.number_of_suppliable_towns(
            [],
            []
        )

        self.assertEqual(result, 0)