from __future__ import annotations
from power_grid.simple_types import Resource, PowerPlantNumber, RequestError
from power_grid.interfaces import InterfacePlayerPowerPlantsPlayerResources

class PlayerResources:
    _resources: dict[Resource, int]
    _power_plant_manager: InterfacePlayerPowerPlantsPlayerResources


    def __init__(
            self,
            power_plant_manager: InterfacePlayerPowerPlantsPlayerResources,
            resources: dict[Resource, int] | None = None
    ) -> None: # for unknown reasons that's the only constructor, which mypy flags for not having type annotation

        if resources is None:
            self._resources: dict[Resource, int] = {
                Resource.COAL: 0,
                Resource.OIL: 0,
                Resource.GARBAGE: 0,
                Resource.URANIUM: 0,
            }
        else:
            self._resources = resources.copy()
        self._power_plant_manager = power_plant_manager


    def remove_power_plant(self, ppn: PowerPlantNumber, removed_resources: dict[Resource, int]) -> None | RequestError:
        resources_backup: dict[Resource, int] = self._resources.copy()

        k: Resource
        v: int
        for k, v in removed_resources.items():
            if self._resources[k]-v < 0:
                self._resources = resources_backup
                return RequestError("Amount of removed elements is more than player has")
            self._resources[k]-=v

        to_return: RequestError | None = self._power_plant_manager.remove_power_plant(ppn, self._resources)

        if to_return is not None:
            self._resources = resources_backup

        return to_return


    def get_resources(self) -> dict[Resource, int]:
        return self._resources.copy()

    def number_of_connectable_cities(self) -> int:
        return self._power_plant_manager.number_of_connectable_cities(self._resources)


    def buy_resources(self, resources: dict[Resource, int]) -> None | RequestError:
        resources_backup: dict[Resource, int] = self._resources.copy()

        k: Resource
        v: int
        for k, v in resources.items():
            self._resources[k]+=v

        if not self._power_plant_manager.can_store_resources(self._resources):
            self._resources = resources_backup
            return RequestError("Capacity is exceeded")

        return None


    def use_power_plant(self, ppns: list[PowerPlantNumber], resources_to_burn: dict[Resource, int]) -> int | RequestError:
        resources_backup: dict[Resource, int] = self._resources.copy()

        k: Resource
        v: int
        for k, v in resources_to_burn.items():
            if self._resources[k] - v < 0:
                self._resources = resources_backup
                return RequestError("Amount of burned elements is more than player has")
            self._resources[k] -= v

        to_return: int | RequestError = self._power_plant_manager.use_power_plant(ppns, resources_to_burn)
        if isinstance(to_return, RequestError):
            self._resources = resources_backup

        return to_return