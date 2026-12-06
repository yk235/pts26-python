# pylint: disable=unused-argument, duplicate-code
"""Interfaces decoupling core components of Power Grid."""
from typing import Mapping, Sequence
from power_grid.simple_types import (
    PhaseStatus,
    PlayerColor,
    PowerPlant,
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
    UNAFFORDABLE: int = 2 ** 63  # cost returned for towns that can not be connected

    def calculate_connecting_cost(
        self, from_cities: Sequence[str], to_cities: Sequence[str]
    ) -> int:
        assert False


class InterfaceGameController:  # pylint: disable=invalid-name
    def select_power_plant_to_bid(
        self, player: PlayerColor, ppn: PowerPlantNumber, first_bid: int
    ) -> RequestError | None:
        assert False

    def do_not_want_power_plant(self, player: PlayerColor) -> RequestError | None:
        assert False

    def bid_for_current_power_plant(
        self, player: PlayerColor, bid: int
    ) -> RequestError | None:
        assert False

    def do_not_bid_for_current_power_plant(self, player: PlayerColor) -> RequestError | None:
        assert False

    def remove_power_plant(
        self, player: PlayerColor, ppn: PowerPlantNumber, resources: list[Resource]
    ) -> RequestError | None:
        assert False

    def buy_resources(
        self, player: PlayerColor, resources: list[Resource]
    ) -> RequestError | None:
        assert False

    def buy_houses(
        self, player: PlayerColor, town_names: list[str]
    ) -> RequestError | None:
        assert False

    def use_power_plants(
        self,
        player: PlayerColor,
        ppns: list[PowerPlantNumber],
        resources_to_burn: list[Resource],
    ) -> RequestError | None:
        assert False

    def get_state(self) -> str:
        assert False


class PowerGridRulesGameInterface:  # pylint: disable=invalid-name
    """External game interface exposed by PowerGridGameAdapter."""

    def select_power_plant_to_bid(
        self, player_id: int, power_plant_number: int, first_bid: int
    ) -> SerializedGameState | RequestError:
        assert False

    def do_not_want_power_plant(self, player_id: int) -> SerializedGameState | RequestError:
        assert False

    def bid_for_current_power_plant(
        self, player_id: int, bid: int
    ) -> SerializedGameState | RequestError:
        assert False

    def do_not_bid_for_current_power_plant(
        self, player_id: int
    ) -> SerializedGameState | RequestError:
        assert False

    def remove_power_plant(
        self, player_id: int, power_plant_number: int, removed_resources: str
    ) -> SerializedGameState | RequestError:
        assert False

    def buy_resources(
        self, player_id: int, resources: str
    ) -> SerializedGameState | RequestError:
        assert False

    def buy_houses(
        self, player_id: int, town_names: list[str]
    ) -> SerializedGameState | RequestError:
        assert False

    def use_power_plants(
        self, player_id: int, power_plant_numbers: list[int], resources_to_burn: str
    ) -> SerializedGameState | RequestError:
        assert False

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


class InterfacePlayerBoardAuction:
    """What the auction needs from PlayerBoardFacade (one instance per player)."""

    def has_enough_money(self, amount: int) -> bool:
        assert False

    def receive_power_plant(self, ppn: PowerPlantNumber, price: int) -> bool:
        """Pay the price and get the plant. False if the player now owns more
        plants than allowed and has to remove one."""
        assert False

    def remove_power_plant(
        self, ppn: PowerPlantNumber, removed_resources: list[Resource]
    ) -> RequestError | None:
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


class InterfacePowerPlantMarketAuction:
    """What AuctionPowerPlants needs from PowerPlantMarket."""

    def can_take_power_plant(
        self, ppn: PowerPlantNumber, price: int
    ) -> RequestError | None:
        """Is the plant in the current market and is the price high enough."""
        assert False

    def take_power_plant(self, ppn: PowerPlantNumber) -> PowerPlant:
        """Remove the plant from the market and draw a replacement."""
        assert False

    def remove_discounted_power_plant(self) -> None:
        """End of the auction: remove the discounted plant if nobody bought it."""
        assert False

    def to_string(self) -> str:
        assert False


class InterfacePowerPlantMarketPhases:
    def prepare_next_turn(self) -> None:
        assert False

    def is_step3_start(self) -> bool:
        assert False

    def start_step2(self) -> None:
        assert False

    def start_step3(self) -> None:
        assert False


class InterfacePhase:
    def start_phase(self, player_order: list[PlayerColor]) -> None:
        assert False

    def get_state(self) -> str:
        assert False


class InterfaceDeterminePlayerOrder:
    def reorder(self) -> list[PlayerColor]:
        assert False

    def game_result(self, powered_towns: Mapping[PlayerColor, int]) -> list[PlayerColor]:
        assert False


class InterfaceAuctionPowerPlants(InterfacePhase):
    def select_power_plant_to_bid(
        self, player: PlayerColor, ppn: PowerPlantNumber, first_bid: int
    ) -> PhaseStatus | RequestError:
        assert False

    def do_not_want_power_plant(self, player: PlayerColor) -> PhaseStatus | RequestError:
        assert False

    def bid_for_current_power_plant(
        self, player: PlayerColor, bid: int
    ) -> PhaseStatus | RequestError:
        assert False

    def do_not_bid_for_current_power_plant(
        self, player: PlayerColor
    ) -> PhaseStatus | RequestError:
        assert False

    def remove_power_plant(
        self, player: PlayerColor, ppn: PowerPlantNumber, resources: list[Resource]
    ) -> PhaseStatus | RequestError:
        assert False


class InterfaceBuyingResources(InterfacePhase):
    def buy_resources(
        self, player: PlayerColor, resources: list[Resource]
    ) -> PhaseStatus | RequestError:
        assert False


class InterfaceBuildingHouses(InterfacePhase):
    def buy_houses(
        self, player: PlayerColor, town_names: list[str]
    ) -> PhaseStatus | RequestError:
        assert False


class InterfaceBureaucracy(InterfacePhase):
    def use_power_plants(
        self,
        player: PlayerColor,
        ppns: list[PowerPlantNumber],
        resources_to_burn: list[Resource],
    ) -> PhaseStatus | RequestError:
        assert False

    def get_powered_towns(self) -> dict[PlayerColor, int]:
        assert False


class InterfaceCheckAndBumpStep:
    def get_step(self) -> int:
        assert False

    def check_and_bump_to_step2(self) -> bool:
        assert False

    def check_and_bump_to_step3(self) -> bool:
        assert False

