# pylint: disable=unused-argument, duplicate-code
from typing import Sequence
from power_grid.simple_types import Resource, PowerPlantNumber, RequestError


class InterfaceResourcePoolResourceMarket:
    def can_take_resources_from_storage_space(self, resources: Sequence[Resource]) -> bool:
        assert False

    def get_from_storage_space(self, resources: Sequence[Resource]) -> None:
        assert False

    def put_resources(self, resources: Sequence[Resource]) -> None:
        assert False

    def take_resources(self, resources: Sequence[Resource]) -> list[Resource]:
        assert False

    def to_string(self) -> str:
        assert False


class InterfacePlayerPowerPlantsPlayerResources:
    def remove_power_plant(self, ppn: PowerPlantNumber, new_resources: Sequence[Resource]) -> None | RequestError:
        assert False

    def number_of_connectable_cities(self, resources: Sequence[Resource]) -> int:
        assert False

    def use_power_plant(self, ppns: list[PowerPlantNumber], resources_to_burn: Sequence[Resource]) -> int | RequestError:
        assert False

    def can_store_resources(self, resources: Sequence[Resource]) -> bool:
        assert False
