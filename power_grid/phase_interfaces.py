# pylint: disable=unused-argument, duplicate-code
"""Interfaces the game phases use to talk to the rest of the game.

The phases (DeterminePlayerOrder, BuyingResources, BuildingHouses,
Bureaucracy, CheckAndBumpStep) only depend on these interfaces, so they can be
tested with fakes and are decoupled from PlayerBoardFacade, Towns,
ResourceMarket and PowerPlantMarket.
"""
from __future__ import annotations
from power_grid.simple_types import (
    PlayerColor, PowerPlantNumber, RequestError, Resource)


class InterfacePlayerBoardPhases:
    """What the phases need from PlayerBoardFacade (one instance per player)."""

    def best_power_plant_number(self) -> PowerPlantNumber | None:
        """Number of the player's best power plant, None if they have none."""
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
        """Store bought resources on the player's power plants. Returns an
        error (and changes nothing) if they can not be stored."""
        assert False

    def use_power_plants(self, ppns: list[PowerPlantNumber],
                         resources_to_burn: list[Resource]) -> int | RequestError:
        """Burn resources, return how many towns the plants can supply."""
        assert False


class InterfaceTownsPhases:
    def buy_houses(self, player: PlayerColor, town_names: list[str],
                   max_money: int) -> int | RequestError:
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


class InterfaceResourceMarketPhases:
    def get_price(self, desired: list[Resource]) -> int | None:
        assert False

    def take_resources(self, resources: list[Resource]) -> None:
        assert False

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
