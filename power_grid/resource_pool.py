import json
from typing import Sequence, Any
from power_grid.interfaces import InterfaceResourcePoolResourceMarket
from power_grid.simple_types import Resource
from power_grid.helpers import resource_list_to_dict, resource_to_string


class ResourcePool(InterfaceResourcePoolResourceMarket):
    _pool: dict[Resource, int]
    _storage_resource: Resource | None
    _storage_count: int

    def __init__(self, pool: Sequence[Resource] | None = None, storage_resource: Resource | None = None, storage_count: int = 0) -> None:
        if storage_count < 0:
            raise ValueError
        if pool is None:
            self._pool = {
                Resource.COAL: 24,
                Resource.OIL: 24,
                Resource.GARBAGE: 24,
                Resource.URANIUM: 12,
            }
        else:
            self._pool = resource_list_to_dict(pool)
        self._storage_count = storage_count
        self._storage_resource = storage_resource

    def can_take_resources_from_storage_space(self, resources: Sequence[Resource]) -> bool:
        res: list[Resource] = list(resources)
        if all(x == self._storage_resource for x in res):
            return len(res) <= self._storage_count
        return False

    def get_from_storage_space(self, resources: Sequence[Resource]) -> None:
        res: list[Resource] = list(resources)
        assert all({x == self._storage_resource for x in res})
        self._storage_count -= len(res)
        assert self._storage_count >= 0

    def put_resources(self, resources: Sequence[Resource]) -> None:
        resource: Resource
        for resource in resources:
            self._pool[resource]+=1

    def take_resources(self, resources: Sequence[Resource]) -> list[Resource]:
        to_return: list[Resource] = []

        resource: Resource
        for resource in resources:
            if self._pool[resource] != 0:
                self._pool[resource] -= 1
                to_return.append(resource)

        return to_return

    def to_string(self) -> str:
        state: Any = {
            "coal": self._pool[Resource.COAL],
            "oil": self._pool[Resource.OIL],
            "garbage": self._pool[Resource.GARBAGE],
            "uranium": self._pool[Resource.URANIUM],
            "storage_space": {resource_to_string(self._storage_resource): self._storage_count}
        }
        return json.dumps(state)

