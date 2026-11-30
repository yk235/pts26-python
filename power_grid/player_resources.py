from __future__ import annotations

from collections.abc import Sequence

from power_grid.simple_types import Resource, PowerPlantNumber, RequestError
from power_grid.interfaces import InterfacePlayerPowerPlantsPlayerResources, InterfaceResourcePoolResourceMarket
from power_grid.helpers import resource_list_to_dict, resource_dict_to_list

class PlayerResources:
    _resources: dict[Resource, int]
    _power_plant_manager: InterfacePlayerPowerPlantsPlayerResources
    _pool: InterfaceResourcePoolResourceMarket


    def __init__(
            self,
            power_plant_manager: InterfacePlayerPowerPlantsPlayerResources,
            pool: InterfaceResourcePoolResourceMarket,
            resources: dict[Resource, int] | None = None
    ) -> None: # for unknown reasons that's the only constructor, which mypy flags for not having type annotation

        self._resources: dict[Resource, int] = {
            Resource.COAL: 0,
            Resource.OIL: 0,
            Resource.GARBAGE: 0,
            Resource.URANIUM: 0,
        }
        if resources is not None:
            self._resources.update(resources)
        self._power_plant_manager = power_plant_manager
        self._pool = pool


    def remove_power_plant(self, ppn: PowerPlantNumber, removed_resources: Sequence[Resource]) -> None | RequestError:
        resources_backup: dict[Resource, int] = self._resources.copy()
        removed_resources_dict: dict[Resource, int] = resource_list_to_dict(removed_resources)

        k: Resource
        v: int
        for k, v in removed_resources_dict.items():
            if self._resources[k]-v < 0:
                self._resources = resources_backup
                return RequestError("Amount of removed elements is more than player has")
            self._resources[k]-=v

        to_return: RequestError | None = self._power_plant_manager.remove_power_plant(ppn, resource_dict_to_list(self._resources))

        if to_return is not None:
            self._resources = resources_backup
        else:
            self._pool.put_resources(removed_resources)

        return to_return


    def get_resources(self) -> dict[Resource, int]:
        return self._resources.copy()

    def number_of_connectable_cities(self) -> int:
        return self._power_plant_manager.number_of_connectable_cities(resource_dict_to_list(self._resources))


    def buy_resources(self, resources: Sequence[Resource]) -> None | RequestError:
        resources_backup: dict[Resource, int] = self._resources.copy()
        resources_dict: dict[Resource, int] = resource_list_to_dict(resources)

        k: Resource
        v: int
        for k, v in resources_dict.items():
            self._resources[k]+=v

        if not self._power_plant_manager.can_store_resources(resource_dict_to_list(self._resources)):
            self._resources = resources_backup
            return RequestError("Capacity is exceeded")

        return None


    def use_power_plant(self, ppns: list[PowerPlantNumber], resources_to_burn: Sequence[Resource]) -> int | RequestError:
        resources_backup: dict[Resource, int] = self._resources.copy()
        resources_to_burn_dict: dict[Resource, int] = resource_list_to_dict(resources_to_burn)

        k: Resource
        v: int
        for k, v in resources_to_burn_dict.items():
            if self._resources[k] - v < 0:
                self._resources = resources_backup
                return RequestError("Amount of burned elements is more than player has")
            self._resources[k] -= v

        to_return: int | RequestError = self._power_plant_manager.use_power_plant(ppns, resources_to_burn)
        if isinstance(to_return, RequestError):
            self._resources = resources_backup
        else:
            self._pool.put_resources(resources_to_burn)

        return to_return