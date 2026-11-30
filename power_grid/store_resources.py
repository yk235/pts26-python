from typing import Sequence
from power_grid.simple_types import Resource, PowerPlant


def _accepted_resource_count(plant: PowerPlant) -> int:
    return len(plant.acceptedResources)


class StoreResources:

    @staticmethod
    def can_store_resources(
        resources: Sequence[Resource],
        powerplants: Sequence[PowerPlant]
    ) -> bool:

        resource_counts: dict[Resource, int] = {}

        resource: Resource
        for resource in resources:
            resource_counts[resource] = resource_counts.get(resource, 0) + 1

        sorted_plants: list[PowerPlant] = sorted(
            powerplants,
            key=_accepted_resource_count
        )

        plant: PowerPlant
        for plant in sorted_plants:
            capacity: int = 2 * plant.resourceAmount

            for resource in plant.acceptedResources:
                stored: int = min(
                    capacity,
                    resource_counts.get(resource, 0)
                )

                resource_counts[resource] = (
                    resource_counts.get(resource, 0) - stored
                )

                capacity -= stored

        count: int
        for count in resource_counts.values():
            if count != 0:
                return False

        return True