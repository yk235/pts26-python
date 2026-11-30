import json
import unittest
from collections.abc import Sequence

from power_grid.helpers import resource_list_to_dict
from power_grid.interfaces import InterfacePlayerPowerPlantsPlayerResources
from power_grid.resource_pool import ResourcePool
from power_grid.simple_types import PowerPlantNumber, Resource, RequestError
from power_grid.player_resources import PlayerResources

class PlayerPowerPlantsFake(InterfacePlayerPowerPlantsPlayerResources):
    # for the testing there will be a total of 5 power plants
    _power_plants: list[PowerPlantNumber]
    _power_plant_stats: dict[int, tuple[Resource, int, int]] = {
        1: (Resource.COAL, 2, 2),
        2: (Resource.OIL, 1, 2),
        3: (Resource.GARBAGE, 1, 3),
        4: (Resource.URANIUM, 2, 4),
        5: (Resource.OIL, 2, 3),
    }

    def __init__(self, power_plants: list[PowerPlantNumber]):
        self._power_plants = power_plants

    def remove_power_plant(self, ppn: PowerPlantNumber, new_resources: Sequence[Resource]) -> None | RequestError:
        new_resources_dict: dict[Resource, int] = resource_list_to_dict(new_resources)

        if ppn.number not in self._power_plant_stats:
            return RequestError("Power plant with this number does not exist")

        power_plants_backup: list[PowerPlantNumber] = self._power_plants.copy()
        if ppn in self._power_plants:
            self._power_plants.remove(ppn)
        else:
            return RequestError("Can't remove power plant player doesn't have")

        if not self.can_store_resources(new_resources):
            self._power_plants = power_plants_backup
            return RequestError("Can't store resources after removal")

        return None

    def number_of_connectable_cities(self, resources: Sequence[Resource]) -> int:
        # in testing will only check if just one power plant can burn the resources
        resources_dict: dict[Resource, int] = resource_list_to_dict(resources)
        power_plant: PowerPlantNumber
        for power_plant in self._power_plants:
            power_plant_stat: None | tuple[Resource, int, int] = self._power_plant_stats.get(power_plant.number)

            if power_plant_stat is not None:
                if resources_dict[power_plant_stat[0]] >= power_plant_stat[1]:
                    return power_plant_stat[2]

        return 0

    def use_power_plant(self, ppns: list[PowerPlantNumber], resources_to_burn: Sequence[Resource]) -> int | RequestError:
        resources_to_burn_dict: dict[Resource, int] = resource_list_to_dict(resources_to_burn)
        resources_that_should_burn: dict[Resource, int] = {
            Resource.COAL: 0,
            Resource.OIL: 0,
            Resource.GARBAGE: 0,
            Resource.URANIUM: 0
        }

        to_return: int = 0
        power_plant: PowerPlantNumber

        for power_plant in ppns:
            if power_plant not in self._power_plants:
                return RequestError("Can't use power plant player doesn't have")

            to_process: tuple[Resource, int, int] | None  = self._power_plant_stats.get(power_plant.number)
            if to_process is not None:
                to_return+=to_process[2]
                resources_that_should_burn[to_process[0]]+=to_process[1]
            else:
                # technically unreachable
                return RequestError("Power plant with this number does not exist")

        if resources_that_should_burn != resources_to_burn_dict:
            return RequestError("Resources planned to burn don't correspond to resources that have to be burned")

        return to_return

    def can_store_resources(self, resources: Sequence[Resource]) -> bool:
        resources_dict: dict[Resource, int] = resource_list_to_dict(resources)

        storable_resources: dict[Resource, int] = {
            Resource.COAL: 0,
            Resource.OIL: 0,
            Resource.GARBAGE: 0,
            Resource.URANIUM: 0
        }

        power_plant: PowerPlantNumber
        for power_plant in self._power_plants:
            to_process: tuple[Resource, int, int] | None = self._power_plant_stats.get(power_plant.number)
            if to_process is not None:
                storable_resources[to_process[0]] += 2*to_process[1]
            else:
                return False

        k: Resource
        v: int
        for k, v in resources_dict.items():
            if storable_resources[k] < v:
                return False
        return True


if __name__ == "__main__":
    unittest.main()


class TestPlayerResources(unittest.TestCase):
    player_resources: PlayerResources

    def setUp(self) -> None:
        self.plant_manager = PlayerPowerPlantsFake([PowerPlantNumber(2), PowerPlantNumber(3), PowerPlantNumber(5)])
        self.player_resources = PlayerResources(
            self.plant_manager,
            ResourcePool(), # can be sociable, because at the time of writing this, there's already a ResourcePool implementation
            {
                Resource.COAL: 0,
                Resource.OIL: 5,
                Resource.GARBAGE: 1,
                Resource.URANIUM: 0
            }
        )

    def test_remove_power_plant(self) -> None:
        self.assertEqual(self.player_resources.remove_power_plant(PowerPlantNumber(1), []),
                         RequestError("Can't remove power plant player doesn't have"))

        self.assertEqual(self.player_resources.remove_power_plant(PowerPlantNumber(2), [Resource.OIL, Resource.OIL]),
                         None)

        self.assertEqual(self.player_resources.remove_power_plant(PowerPlantNumber(3), []),
                         RequestError("Can't store resources after removal"))

        self.assertEqual(self.player_resources.remove_power_plant(PowerPlantNumber(5), [Resource.OIL, Resource.OIL]),
                         RequestError("Can't store resources after removal"))

        self.assertEqual(self.player_resources.remove_power_plant(PowerPlantNumber(6), []),
                         RequestError("Power plant with this number does not exist"))

        self.assertEqual(self.player_resources.remove_power_plant(PowerPlantNumber(2), [Resource.COAL]),
                         RequestError("Amount of removed elements is more than player has"))

        # Testing resource pool
        self.assertEqual(json.loads(self.player_resources._pool.to_string()), {
            "coal": 24,
            "oil": 26,
            "garbage": 24,
            "uranium": 12,
            "storage_space": {
                "none": 0
            }
        })


    def test_number_of_connectable_cities(self) -> None:
        # all it does is reroute the call, so no extensive testing needed
        self.assertEqual(self.player_resources.number_of_connectable_cities(), 2)


    def test_buy_resources(self) -> None:
        self.assertEqual(self.player_resources.buy_resources([Resource.COAL]),
                         RequestError("Capacity is exceeded"))

        self.assertEqual(self.player_resources.buy_resources([Resource.OIL, Resource.GARBAGE]),
                         None)


    def test_use_power_plant(self) -> None:
        self.assertEqual(self.player_resources.use_power_plant([PowerPlantNumber(2)], [Resource.COAL]),
                         RequestError("Amount of burned elements is more than player has"))

        self.assertEqual(self.player_resources.use_power_plant([PowerPlantNumber(1)], []),
                         RequestError("Can't use power plant player doesn't have"))

        self.assertEqual(self.player_resources.use_power_plant([PowerPlantNumber(2), PowerPlantNumber(3)], [
            Resource.OIL, Resource.OIL, Resource.OIL, Resource.OIL, Resource.OIL, Resource.GARBAGE
        ]),
        RequestError("Resources planned to burn don't correspond to resources that have to be burned"))

        self.assertEqual(self.player_resources.use_power_plant([PowerPlantNumber(2), PowerPlantNumber(3)],
                                                               [Resource.OIL, Resource.GARBAGE]),
                         5)

        self.assertEqual(json.loads(self.player_resources._pool.to_string()), {
            "coal": 24,
            "oil": 25,
            "garbage": 25,
            "uranium": 12,
            "storage_space": {
                "none": 0
            }
        })