"""Facade combining a player's money, power plants and resources."""
from __future__ import annotations

import json
from typing import Mapping

from power_grid.interfaces import (
    InterfaceResourceMarketPlayerBoard,
    InterfaceResourcePoolResourceMarket,
)
from power_grid.interfaces import (
    InterfacePlayerBoardAuction,
    InterfacePlayerBoardPhases,
)
from power_grid.player_money import PlayerMoney
from power_grid.player_power_plants import PlayerPowerPlants
from power_grid.player_resources import PlayerResources
from power_grid.simple_types import (
    PlayerColor,
    PowerPlant,
    PowerPlantNumber,
    RequestError,
    Resource,
)


class PlayerBoardFacade(InterfacePlayerBoardPhases, InterfacePlayerBoardAuction):
    """A facade combining a player's money, power plants and resources.

    ``power_plant_catalog`` supplies the PowerPlant data for each number.
    The auction/market code can pass its catalog here; the facade does not
    invent plant statistics from a PowerPlantNumber.
    """

    def __init__(  # pylint: disable=too-many-arguments, too-many-positional-arguments
        self,
        color: PlayerColor,
        resource_market: InterfaceResourceMarketPlayerBoard,
        resource_pool: InterfaceResourcePoolResourceMarket,
        power_plant_catalog: Mapping[int, PowerPlant],
        plant_limit: int = 3,
    ) -> None:
        self.color: PlayerColor = color
        self._money: PlayerMoney = PlayerMoney(color)
        self._power_plants: PlayerPowerPlants = PlayerPowerPlants(plant_limit)
        self._resources: PlayerResources = PlayerResources(
            self._power_plants, resource_pool
        )
        self._resource_market: InterfaceResourceMarketPlayerBoard = resource_market
        self._power_plant_catalog: Mapping[int, PowerPlant] = power_plant_catalog

    def best_power_plant_number(self) -> PowerPlantNumber:
        return self._power_plants.best_power_plant()

    def outstanding_money(self) -> int:
        return self._money.outstanding_money()

    def spend_money(self, amount: int) -> None:
        self._money.spend_money(amount)

    def number_of_connectable_cities(self) -> int:
        return self._resources.number_of_connectable_cities()

    def has_enough_money(self, amount: int) -> bool:
        return self._money.has_enough_money(amount)

    def receive_money(self, number_of_towns: int) -> None:
        self._money.receive_money(number_of_towns)

    def receive_power_plant(
        self,
        ppn: PowerPlantNumber,
        price: int,
    ) -> bool:
        if price < 0:
            return False
        if not self._money.has_enough_money(price):
            return False

        plant: PowerPlant | None = self._power_plant_catalog.get(ppn.number)
        if plant is None or plant.number != ppn:
            return False

        # PlayerPowerPlants deliberately adds the plant and returns False
        # when the player is now over the limit. The caller must then remove
        # one of the player's plants, as required by Power Grid rules.
        within_limit: bool = self._power_plants.receive_power_plant(plant)
        self._money.spend_money(price)
        return within_limit

    def remove_power_plant(
        self,
        ppn: PowerPlantNumber,
        removed_resources: list[Resource],
    ) -> RequestError | None:
        return self._resources.remove_power_plant(
            ppn,
            removed_resources,
        )

    def buy_resources(self, resources: list[Resource]) -> RequestError | None:
        price: int | None = self._resource_market.get_price(resources)
        if price is None:
            return RequestError("Not enough resources in the market or storage")
        if not self._money.has_enough_money(price):
            return RequestError("Not enough money")

        result: RequestError | None = self._resources.buy_resources(resources)
        if result is not None:
            return result

        # get_price has already verified that the market can supply this
        # exact request, so taking the resources should now be safe.
        self._resource_market.take_resources(resources)
        self._money.spend_money(price)
        return None

    def buy_power_plants(
        self,
        ppns: list[PowerPlantNumber],
        resources_to_burn: list[Resource],
    ) -> RequestError | None:
        """Register plants already won in the auction.

        The auction phase is responsible for collecting the bids (use
        ``spend_money`` for that). If a plant puts the player above the plant
        limit, it is still received and the caller must remove an old plant.
        ``resources_to_burn`` is reserved for the removal operation.
        """
        del resources_to_burn
        plants: list[PowerPlant] = []
        for ppn in ppns:
            plant: PowerPlant | None = self._power_plant_catalog.get(ppn.number)
            if plant is None or plant.number != ppn:
                return RequestError("Power plant not found")
            plants.append(plant)

        for plant in plants:
            if plant is not None:
                self._power_plants.receive_power_plant(plant)
        return None

    def use_power_plants(
        self,
        player: PlayerColor,
        ppns: list[PowerPlantNumber],
        resources_to_burn: list[Resource],
    ) -> int | RequestError:
        if player != self.color:
            return RequestError("Player color does not match this player board")
        return self._resources.use_power_plant(
            ppns,
            resources_to_burn,
        )

    def state(self) -> str:
        """Return a JSON representation of this player's board."""
        power_plants: list[dict[str, object]] = [
            {
                "number": plant.number.number,
                "acceptedResources": [
                    resource.name for resource in plant.acceptedResources
                ],
                "resourceAmount": plant.resourceAmount,
                "numberOfCities": plant.numberOfCities,
            }
            for plant in self._power_plants.power_plants
        ]
        resources: dict[str, int] = {
            resource.name.lower(): count
            for resource, count in self._resources.get_resources().items()
        }
        return json.dumps(
            {
                "player": self.color.name,
                "money": self.outstanding_money(),
                "powerPlants": power_plants,
                "resources": resources,
            },
            sort_keys=True,
        )
