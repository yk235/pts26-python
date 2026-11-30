from collections.abc import Sequence
from power_grid.simple_types import Resource

# helpers to correct bad args in PlayerResources and PlayerPowerPlants classes
def resource_list_to_dict(resource_list: Sequence[Resource]) -> dict[Resource, int]:
    init_dict: dict[Resource, int] = {
        Resource.COAL: 0,
        Resource.OIL: 0,
        Resource.GARBAGE: 0,
        Resource.URANIUM: 0
    }

    resource: Resource
    for resource in resource_list:
        init_dict[resource]+=1

    return init_dict

def resource_dict_to_list(resource_dict: dict[Resource, int]) -> list[Resource]:
    res = []
    k: Resource
    v: int
    for k, v in resource_dict.items():
        for i in range(v):
            res.append(k)

    return res
