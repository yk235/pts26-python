"""Player's power plant collection and resource storage/usage checks."""
from typing import Sequence
from power_grid.interfaces import InterfacePlayerPowerPlantsPlayerResources
from power_grid.maximum_number_of_usable_power_plants import (
    MaximumNumberOfUsablePowerPlants,
)
from power_grid.simple_types import PowerPlant, PowerPlantNumber, RequestError, Resource
from power_grid.store_resources import StoreResources
from power_grid.use_power_plants import UsePowerPlants


class PlayerPowerPlants(InterfacePlayerPowerPlantsPlayerResources):

    def __init__(self, plant_limit: int = 3) -> None:
        self.power_plants: list[PowerPlant] = []
        self.plant_limit: int = plant_limit

    def best_power_plant(self) -> PowerPlantNumber:
        if not self.power_plants:
            return PowerPlantNumber(0)

        best: PowerPlant = self.power_plants[0]
        for plant in self.power_plants:
            if plant.number.number > best.number.number:
                best = plant
        return best.number

    def receive_power_plant(self, pp: PowerPlant) -> bool:
        self.power_plants.append(pp)
        return len(self.power_plants) <= self.plant_limit

    def remove_power_plant(
        self,
        ppn: PowerPlantNumber,
        new_resources: Sequence[Resource],
    ) -> RequestError | None:
        remaining_plants: list[PowerPlant] = [
            plant for plant in self.power_plants if plant.number != ppn
        ]
        if len(remaining_plants) == len(self.power_plants):
            return RequestError("Power plant not found")

        if not StoreResources.can_store_resources(new_resources, remaining_plants):
            return RequestError("Not enough storage space")

        self.power_plants = remaining_plants
        return None

    def number_of_connectable_cities(self, resources: Sequence[Resource]) -> int:
        return MaximumNumberOfUsablePowerPlants.number_of_suppliable_towns(
            resources,
            self.power_plants,
        )

    def can_store_resources(self, resources: Sequence[Resource]) -> bool:
        return StoreResources.can_store_resources(resources, self.power_plants)

    def use_power_plant(
        self,
        ppns: Sequence[PowerPlantNumber],
        resources_to_burn: Sequence[Resource],
    ) -> int | RequestError:
        selected_plants: list[PowerPlant] = []
        for ppn in ppns:
            found: bool = False
            for plant in self.power_plants:
                if plant.number == ppn:
                    if plant in selected_plants:
                        return RequestError("Duplicate power plant")
                    selected_plants.append(plant)
                    found = True
                    break
            if not found:
                return RequestError("Power plant not found")

        required_resources: int = sum(
            plant.resourceAmount for plant in selected_plants
        )
        if len(resources_to_burn) != required_resources:
            return RequestError("Incorrect resource amount")

        return UsePowerPlants.number_of_suppliable_towns(
            resources_to_burn,
            selected_plants,
        )
