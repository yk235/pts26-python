# pylint: disable=unused-argument, duplicate-code, invalid-name
"""Interfaces the game phases and GameController use to decouple components.

The phases (DeterminePlayerOrder, BuyingResources, BuildingHouses,
Bureaucracy, CheckAndBumpStep) and GameController only depend on these
interfaces, so they can be tested with fakes and are decoupled from
PlayerBoardFacade, Towns, ResourceMarket, PowerPlantMarket and AuctionPowerPlants.
"""
from __future__ import annotations
from typing import Mapping
from power_grid.interfaces import InterfaceResourceMarketPlayerBoard
from power_grid.simple_types import (
    PhaseStatus,
    PlayerColor,
    PowerPlantNumber,
    RequestError,
    Resource,
)


class InterfacePlayerBoardPhases:
    """What the phases need from PlayerBoardFacade (one instance per player)."""

    def best_power_plant_number(self) -> PowerPlantNumber | None:
        """Number of the player's best power plant, None or 0 if they have none."""
        assert False

    def outstanding_money(self) -> int:
        assert False

    def has_enough_money(self, amount: int) -> bool:
        assert False

    def spend_money(self, amount: int) -> None:
        assert False

    def receive_money(self, number_of_towns: int) -> None:
        """Pay the player according to the number of powered towns."""
        assert False

    def buy_resources(self, resources: list[Resource]) -> RequestError | None:
        """Buy resources from the market, pay for them, and store them."""
        assert False

    def use_power_plants(
        self,
        player: PlayerColor,
        ppns: list[PowerPlantNumber],
        resources_to_burn: list[Resource],
    ) -> int | RequestError:
        """Burn resources, return how many towns the plants can supply."""
        assert False


class InterfaceTownsPhases:
    def buy_houses(
        self, player: PlayerColor, town_names: list[str], max_money: int
    ) -> int | RequestError:
        """Build houses, return the total price (houses + connections)."""
        assert False

    def get_number_of_houses(self, player: PlayerColor) -> int:
        assert False

    def get_max_number_of_houses(self) -> int:
        """Largest number of houses any single player has."""
        assert False

    def start_step2(self) -> None:
        assert False

    def start_step3(self) -> None:
        assert False


class InterfaceResourceMarketPhases(InterfaceResourceMarketPlayerBoard):
    def refill(self) -> None:
        assert False

    def start_step2(self) -> None:
        assert False

    def start_step3(self) -> None:
        assert False


class InterfacePowerPlantMarketPhases:
    def prepare_next_turn(self) -> None:
        assert False

    def is_step3_start(self) -> bool:
        assert False

    def start_step3(self) -> None:
        assert False


class InterfacePhase:
    def startPhase(self, playerOrder: list[PlayerColor]) -> None:
        assert False

    def getState(self) -> str:
        assert False


class InterfaceDeterminePlayerOrder:
    def reorder(self) -> list[PlayerColor]:
        assert False

    def gameResult(self, poweredTowns: Mapping[PlayerColor, int]) -> list[PlayerColor]:
        assert False


class InterfaceAuctionPowerPlants(InterfacePhase):
    def selectPowerPlantToBid(
        self, player: PlayerColor, ppn: PowerPlantNumber, firstBid: int
    ) -> PhaseStatus | RequestError:
        assert False

    def doNotWantPowerPlant(self, player: PlayerColor) -> PhaseStatus | RequestError:
        assert False

    def bidForCurrentPowerPlant(
        self, player: PlayerColor, bid: int
    ) -> PhaseStatus | RequestError:
        assert False

    def doNotBidForCurrentPowerPlant(
        self, player: PlayerColor
    ) -> PhaseStatus | RequestError:
        assert False

    def removePowerPlant(
        self, player: PlayerColor, ppn: PowerPlantNumber, resources: list[Resource]
    ) -> PhaseStatus | RequestError:
        assert False


class InterfaceBuyingResources(InterfacePhase):
    def buyResources(
        self, player: PlayerColor, resources: list[Resource]
    ) -> PhaseStatus | RequestError:
        assert False


class InterfaceBuildingHouses(InterfacePhase):
    def buyHouses(
        self, player: PlayerColor, townNames: list[str]
    ) -> PhaseStatus | RequestError:
        assert False


class InterfaceBureaucracy(InterfacePhase):
    def usePowerPlants(
        self,
        player: PlayerColor,
        ppns: list[PowerPlantNumber],
        resourcesToBurn: list[Resource],
    ) -> PhaseStatus | RequestError:
        assert False

    def getPoweredTowns(self) -> dict[PlayerColor, int]:
        assert False


class InterfaceCheckAndBumpStep:
    def getStep(self) -> int:
        assert False

    def checkAndBumpToStep2(self) -> bool:
        assert False

    def checkAndBumpToStep3(self) -> bool:
        assert False
