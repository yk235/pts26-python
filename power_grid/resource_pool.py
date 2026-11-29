import json
from typing import Sequence, Any
from power_grid.interfaces import InterfaceResourcePoolResourceMarket
from power_grid.simple_types import Resource


class ResourcePool(InterfaceResourcePoolResourceMarket):
    _pool: dict[Resource, int]

    def __init__(self) -> None:
        self._pool = {
            Resource.COAL: 24,
            Resource.OIL: 24,
            Resource.GARBAGE: 24,
            Resource.URANIUM: 12,
        }

    def can_take_resources_from_storage_space(self, resources: Sequence[Resource]) -> bool:
        pass

    def get_from_storage_space(self, resources: Sequence[Resource]) -> None:
        pass

    def put_resources(self, resources: Sequence[Resource]):
        pass

    def take_resources(self, resources: Sequence[Resource]) -> list[Resource]:
        pass

    def to_string(self) -> str:
        state: Any = {
            "coal": self._pool[Resource.COAL],
            "oil": self._pool[Resource.OIL],
            "garbage": self._pool[Resource.GARBAGE],
            "uranium": self._pool[Resource.URANIUM]
        }
        return json.dumps(state)