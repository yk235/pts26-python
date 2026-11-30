from typing import Sequence
from power_grid.simple_types import Resource, PowerPlant, PowerPlantNumber, RequestError
from power_grid.interfaces import InterfacePlayerPowerPlantsPlayerResources
from power_grid.store_resources import StoreResources
from power_grid.use_power_plants import UsePowerPlants
from power_grid.maximum_number_of_usable_power_plants import MaximumNumberOfUsablePowerPlants


class PlayerPowerPlants(InterfacePlayerPowerPlantsPlayerResources):

    def __init__(self, plant_limit: int = 3) -> None:
        self.power_plants: list[PowerPlant] = []
        self.plant_limit: int = plant_limit

    @staticmethod
    def _expand_resources(
        resources: dict[Resource, int]
    ) -> list[Resource]:

        result: list[Resource] = []

        resource: Resource
        count: int

        for resource, count in resources.items():
            result.extend([resource] * count)

        return result

    @staticmethod
    def _has_negative_resources(
        resources: dict[Resource, int]
    ) -> bool:

        count: int
        for count in resources.values():
            if count < 0:
                return True

        return False

    def best_power_plant(self) -> PowerPlantNumber:

        if not self.power_plants:
            return PowerPlantNumber(0)

        best: PowerPlant = self.power_plants[0]

        plant: PowerPlant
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
        new_resources: dict[Resource, int]
    ) -> RequestError | None:

        remaining_plants: list[PowerPlant] = []

        plant: PowerPlant
        for plant in self.power_plants:
            if plant.number != ppn:
                remaining_plants.append(plant)

        if len(remaining_plants) == len(self.power_plants):
            return RequestError("Power plant not found")

        if not self._can_store(new_resources, remaining_plants):
            return RequestError("Not enough storage space")

        self.power_plants = remaining_plants

        return None

    def number_of_connectable_cities(
        self,
        resources: dict[Resource, int]
    ) -> int:

        if self._has_negative_resources(resources):
            return 0

        return MaximumNumberOfUsablePowerPlants.number_of_suppliable_towns(
            self._expand_resources(resources),
            self.power_plants
        )

    def _can_store(
        self,
        resources: dict[Resource, int],
        plants: Sequence[PowerPlant]
    ) -> bool:

        if self._has_negative_resources(resources):
            return False

        return StoreResources.can_store_resources(
            self._expand_resources(resources),
            plants
        )

    def can_store_resources(
        self,
        resources: dict[Resource, int]
    ) -> bool:

        return self._can_store(resources, self.power_plants)

    def use_power_plant(
        self,
        ppns: Sequence[PowerPlantNumber],
        resources_to_burn: dict[Resource, int]
    ) -> int | RequestError:

        if self._has_negative_resources(resources_to_burn):
            return RequestError("Invalid resource amount")

        selected_plants: list[PowerPlant] = []

        ppn: PowerPlantNumber
        plant: PowerPlant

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

        required_resources: int = 0

        for plant in selected_plants:
            required_resources += plant.resourceAmount

        if sum(resources_to_burn.values()) != required_resources:
            return RequestError("Incorrect resource amount")

        return UsePowerPlants.number_of_suppliable_towns(
            self._expand_resources(resources_to_burn),
            selected_plants
        )