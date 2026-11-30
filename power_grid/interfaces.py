# pylint: disable=unused-argument, duplicate-code
"""Interfaces decoupling core components of Power Grid."""
from typing import Sequence
from power_grid.simple_types import (
    PlayerColor,
    PowerPlantNumber,
    RequestError,
    Resource,
    SerializedGameState,
)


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


class InterfaceResourceMarketPlayerBoard:
    def get_price(self, desired: list[Resource]) -> int | None:
        assert False

    def take_resources(self, resources: list[Resource]) -> None:
        assert False


class InterfacePlayerPowerPlantsPlayerResources:
    def remove_power_plant(
        self, ppn: PowerPlantNumber, new_resources: Sequence[Resource]
    ) -> None | RequestError:
        assert False

    def number_of_connectable_cities(self, resources: Sequence[Resource]) -> int:
        assert False

    def use_power_plant(
        self, ppns: list[PowerPlantNumber], resources_to_burn: Sequence[Resource]
    ) -> int | RequestError:
        assert False

    def can_store_resources(self, resources: Sequence[Resource]) -> bool:
        assert False


class InterfaceConnections:
    def calculate_connecting_cost(
        self, from_cities: Sequence[str], to_cities: Sequence[str]
    ) -> int:
        assert False


class InterfaceGameController:  # pylint: disable=invalid-name
    def selectPowerPlantToBid(
        self, player: PlayerColor, ppn: PowerPlantNumber, firstBid: int
    ) -> RequestError | None:
        assert False

    def doNotWantPowerPlant(self, player: PlayerColor) -> RequestError | None:
        assert False

    def bidForCurrentPowerPlant(
        self, player: PlayerColor, bid: int
    ) -> RequestError | None:
        assert False

    def doNotBidForCurrentPowerPlant(self, player: PlayerColor) -> RequestError | None:
        assert False

    def removePowerPlant(
        self, player: PlayerColor, ppn: PowerPlantNumber, resources: list[Resource]
    ) -> RequestError | None:
        assert False

    def buyResources(
        self, player: PlayerColor, resources: list[Resource]
    ) -> RequestError | None:
        assert False

    def buyHouses(
        self, player: PlayerColor, townNames: list[str]
    ) -> RequestError | None:
        assert False

    def usePowerPlants(
        self,
        player: PlayerColor,
        ppns: list[PowerPlantNumber],
        resourcesToBurn: list[Resource],
    ) -> RequestError | None:
        assert False

    def getState(self) -> str:
        assert False


class PowerGridRulesGameInterface:  # pylint: disable=invalid-name
    """External game interface exposed by PowerGridGameAdapter."""

    def selectPowerPlantToBid(
        self, playerId: int, powerPlantNumber: int, firstBid: int
    ) -> SerializedGameState | RequestError:
        assert False

    def doNotWantPowerPlant(self, playerId: int) -> SerializedGameState | RequestError:
        assert False

    def bidForCurrentPowerPlant(
        self, playerId: int, bid: int
    ) -> SerializedGameState | RequestError:
        assert False

    def doNotBidForCurrentPowerPlant(
        self, playerId: int
    ) -> SerializedGameState | RequestError:
        assert False

    def removePowerPlant(
        self, playerId: int, powerPlantNumber: int, removedResources: str
    ) -> SerializedGameState | RequestError:
        assert False

    def buyResources(
        self, playerId: int, resources: str
    ) -> SerializedGameState | RequestError:
        assert False

    def buyHouses(
        self, playerId: int, townNames: list[str]
    ) -> SerializedGameState | RequestError:
        assert False

    def usePowerPlants(
        self, playerId: int, powerPlantNumbers: list[int], resourcesToBurn: str
    ) -> SerializedGameState | RequestError:
        assert False
