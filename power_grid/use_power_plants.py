from typing import Sequence
from power_grid.simple_types import Resource, PowerPlant, RequestError


def _accepted_resource_count(plant: PowerPlant) -> int:
    return len(plant.acceptedResources)


class UsePowerPlants:

    @staticmethod
    def number_of_suppliable_towns(
        resources: Sequence[Resource],
        powerplants: Sequence[PowerPlant]
    ) -> RequestError | int:

        resource_counts: dict[Resource, int] = {}

        resource: Resource
        for resource in resources:
            resource_counts[resource] = resource_counts.get(resource, 0) + 1

        sorted_plants: list[PowerPlant] = sorted(
            powerplants,
            key=_accepted_resource_count
        )

        total_cities: int = 0

        plant: PowerPlant
        for plant in sorted_plants:
            required: int = plant.resourceAmount

            for resource in plant.acceptedResources:
                used: int = min(
                    required,
                    resource_counts.get(resource, 0)
                )

                resource_counts[resource] = (
                    resource_counts.get(resource, 0) - used
                )

                required -= used

            if required != 0:
                return RequestError("Not enough resources")

            total_cities += plant.numberOfCities

        return total_cities