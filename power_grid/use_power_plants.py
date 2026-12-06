from typing import Sequence
from power_grid.simple_types import Resource, PowerPlant, RequestError


def _accepted_resource_count(plant: PowerPlant) -> int:
    return len(plant.acceptedResources)


def _can_assign_resources(
    plants: list[PowerPlant],
    plant_idx: int,
    counts: dict[Resource, int],
) -> bool:
    if plant_idx == len(plants):
        return True

    plant = plants[plant_idx]
    needed = plant.resourceAmount
    if needed < 0:
        return False
    if needed == 0:
        return _can_assign_resources(plants, plant_idx + 1, counts)

    accepted = plant.acceptedResources

    def allocate_for_plant(fuel_idx: int, remaining: int) -> bool:
        if remaining == 0:
            return _can_assign_resources(plants, plant_idx + 1, counts)
        if fuel_idx == len(accepted):
            return False

        fuel = accepted[fuel_idx]
        available = counts.get(fuel, 0)
        max_take = min(remaining, available)

        # Try taking more first so we don't split unnecessarily, then backtrack
        for take in range(max_take, -1, -1):
            if take > 0:
                counts[fuel] = available - take
            if allocate_for_plant(fuel_idx + 1, remaining - take):
                return True
            if take > 0:
                counts[fuel] = available

        return False

    return allocate_for_plant(0, needed)


class UsePowerPlants:

    @staticmethod
    def number_of_suppliable_towns(
        resources: Sequence[Resource],
        powerplants: Sequence[PowerPlant],
    ) -> RequestError | int:
        counts: dict[Resource, int] = {}
        for resource in resources:
            counts[resource] = counts.get(resource, 0) + 1

        # Ordering plants with fewer accepted fuels first prunes dead ends earlier
        ordered_plants = sorted(powerplants, key=_accepted_resource_count)

        if not _can_assign_resources(ordered_plants, 0, counts):
            return RequestError("Not enough resources")

        return sum(plant.numberOfCities for plant in ordered_plants)