# pylint: disable=invalid-name, too-many-arguments, too-many-positional-arguments, too-many-instance-attributes
"""Central game flow controller coordinating Power Grid phases and steps."""
from __future__ import annotations
from typing import Callable
from power_grid.interfaces import InterfaceGameController
from power_grid.interfaces import (
    InterfaceAuctionPowerPlants,
    InterfaceBuildingHouses,
    InterfaceBureaucracy,
    InterfaceBuyingResources,
    InterfaceCheckAndBumpStep,
    InterfaceDeterminePlayerOrder,
    InterfacePhase,
)
from power_grid.simple_types import (
    GamePhase,
    PhaseStatus,
    PlayerColor,
    PowerPlantNumber,
    RequestError,
    Resource,
)


class GameController(InterfaceGameController):
    _isFirstTurn: bool
    _gamePhase: GamePhase
    _playerOrder: list[PlayerColor]
    _order: InterfaceDeterminePlayerOrder
    _auction: InterfaceAuctionPowerPlants
    _buyingResources: InterfaceBuyingResources
    _buildingHouses: InterfaceBuildingHouses
    _bureaucracy: InterfaceBureaucracy
    _stepChecker: InterfaceCheckAndBumpStep

    def __init__(
        self,
        order: InterfaceDeterminePlayerOrder,
        auction: InterfaceAuctionPowerPlants,
        buying_resources: InterfaceBuyingResources,
        building_houses: InterfaceBuildingHouses,
        bureaucracy: InterfaceBureaucracy,
        step_checker: InterfaceCheckAndBumpStep,
    ) -> None:
        self._isFirstTurn = True
        self._order = order
        self._auction = auction
        self._buyingResources = buying_resources
        self._buildingHouses = building_houses
        self._bureaucracy = bureaucracy
        self._stepChecker = step_checker

        # Ordering players for the first time with game phase initialization
        self._playerOrder = self._order.reorder()
        self._begin(GamePhase.AuctionPowerPlants, self._auction)

    def _begin(self, phase: GamePhase, phase_handle: InterfacePhase) -> None:
        self._gamePhase = phase
        phase_handle.start_phase(self._playerOrder)

    def _progress_phase(self) -> None:
        match self._gamePhase:
            case GamePhase.AuctionPowerPlants:
                if self._isFirstTurn:
                    self._playerOrder = self._order.reorder()
                self._stepChecker.check_and_bump_to_step3()
                self._begin(GamePhase.BuyResources, self._buyingResources)
            case GamePhase.BuyResources:
                self._begin(GamePhase.BuyHouses, self._buildingHouses)
            case GamePhase.BuyHouses:
                self._stepChecker.check_and_bump_to_step2()
                self._begin(GamePhase.Bureaucracy, self._bureaucracy)
            case GamePhase.Bureaucracy:
                self._isFirstTurn = False
                self._stepChecker.check_and_bump_to_step3()
                self._playerOrder = self._order.reorder()
                self._begin(GamePhase.AuctionPowerPlants, self._auction)
            case GamePhase.GameEnd:
                pass

    def _handle(
        self,
        expected: GamePhase,
        call: Callable[[], PhaseStatus | RequestError],
    ) -> RequestError | None:
        if self._gamePhase == GamePhase.GameEnd:
            return RequestError("The game has ended!")
        if self._gamePhase != expected:
            return RequestError("Wrong game phase!")
        res = call()
        if isinstance(res, RequestError):
            return res
        if res == PhaseStatus.PhaseEnds:
            self._progress_phase()
        elif res == PhaseStatus.GameEnds:
            self._gamePhase = GamePhase.GameEnd
        return None

    def select_power_plant_to_bid(
        self, player: PlayerColor, ppn: PowerPlantNumber, first_bid: int
    ) -> RequestError | None:
        return self._handle(
            GamePhase.AuctionPowerPlants,
            lambda: self._auction.select_power_plant_to_bid(player, ppn, first_bid),
        )

    def do_not_want_power_plant(self, player: PlayerColor) -> RequestError | None:
        return self._handle(
            GamePhase.AuctionPowerPlants,
            lambda: self._auction.do_not_want_power_plant(player),
        )

    def bid_for_current_power_plant(
        self, player: PlayerColor, bid: int
    ) -> RequestError | None:
        return self._handle(
            GamePhase.AuctionPowerPlants,
            lambda: self._auction.bid_for_current_power_plant(player, bid),
        )

    def do_not_bid_for_current_power_plant(
        self, player: PlayerColor
    ) -> RequestError | None:
        return self._handle(
            GamePhase.AuctionPowerPlants,
            lambda: self._auction.do_not_bid_for_current_power_plant(player),
        )

    def remove_power_plant(
        self, player: PlayerColor, ppn: PowerPlantNumber, resources: list[Resource]
    ) -> RequestError | None:
        return self._handle(
            GamePhase.AuctionPowerPlants,
            lambda: self._auction.remove_power_plant(player, ppn, resources),
        )

    def buy_resources(
        self, player: PlayerColor, resources: list[Resource]
    ) -> RequestError | None:
        return self._handle(
            GamePhase.BuyResources,
            lambda: self._buyingResources.buy_resources(player, resources),
        )

    def buy_houses(
        self, player: PlayerColor, town_names: list[str]
    ) -> RequestError | None:
        return self._handle(
            GamePhase.BuyHouses,
            lambda: self._buildingHouses.buy_houses(player, town_names),
        )

    def use_power_plants(
        self,
        player: PlayerColor,
        ppns: list[PowerPlantNumber],
        resources_to_burn: list[Resource],
    ) -> RequestError | None:
        return self._handle(
            GamePhase.Bureaucracy,
            lambda: self._bureaucracy.use_power_plants(player, ppns, resources_to_burn),
        )

    def get_state(self) -> str:
        match self._gamePhase:
            case GamePhase.AuctionPowerPlants:
                return self._auction.get_state()
            case GamePhase.BuyResources:
                return self._buyingResources.get_state()
            case GamePhase.BuyHouses:
                return self._buildingHouses.get_state()
            case GamePhase.Bureaucracy:
                return self._bureaucracy.get_state()
            case GamePhase.GameEnd:
                ranking = self._order.game_result(self._bureaucracy.get_powered_towns())
                return ",".join(c.name for c in ranking)
        return ""
