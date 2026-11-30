# pylint: disable=invalid-name, too-many-arguments, too-many-positional-arguments, too-many-instance-attributes
"""Central game flow controller coordinating Power Grid phases and steps."""
from __future__ import annotations
from typing import Callable
from power_grid.interfaces import InterfaceGameController
from power_grid.phase_interfaces import (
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
        buyingResources: InterfaceBuyingResources,
        buildingHouses: InterfaceBuildingHouses,
        bureaucracy: InterfaceBureaucracy,
        stepChecker: InterfaceCheckAndBumpStep,
    ) -> None:
        self._isFirstTurn = True
        self._order = order
        self._auction = auction
        self._buyingResources = buyingResources
        self._buildingHouses = buildingHouses
        self._bureaucracy = bureaucracy
        self._stepChecker = stepChecker

        # Ordering players for the first time with game phase initialization
        self._playerOrder = self._order.reorder()
        self._begin(GamePhase.AuctionPowerPlants, self._auction)

    def _begin(self, phase: GamePhase, phase_handle: InterfacePhase) -> None:
        self._gamePhase = phase
        phase_handle.startPhase(self._playerOrder)

    def _progressPhase(self) -> None:
        match self._gamePhase:
            case GamePhase.AuctionPowerPlants:
                if self._isFirstTurn:
                    self._playerOrder = self._order.reorder()
                self._stepChecker.checkAndBumpToStep3()
                self._begin(GamePhase.BuyResources, self._buyingResources)
            case GamePhase.BuyResources:
                self._begin(GamePhase.BuyHouses, self._buildingHouses)
            case GamePhase.BuyHouses:
                self._stepChecker.checkAndBumpToStep2()
                self._begin(GamePhase.Bureaucracy, self._bureaucracy)
            case GamePhase.Bureaucracy:
                self._isFirstTurn = False
                self._stepChecker.checkAndBumpToStep3()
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
            self._progressPhase()
        elif res == PhaseStatus.GameEnds:
            self._gamePhase = GamePhase.GameEnd
        return None

    def selectPowerPlantToBid(
        self, player: PlayerColor, ppn: PowerPlantNumber, firstBid: int
    ) -> RequestError | None:
        return self._handle(
            GamePhase.AuctionPowerPlants,
            lambda: self._auction.selectPowerPlantToBid(player, ppn, firstBid),
        )

    def doNotWantPowerPlant(self, player: PlayerColor) -> RequestError | None:
        return self._handle(
            GamePhase.AuctionPowerPlants,
            lambda: self._auction.doNotWantPowerPlant(player),
        )

    def bidForCurrentPowerPlant(
        self, player: PlayerColor, bid: int
    ) -> RequestError | None:
        return self._handle(
            GamePhase.AuctionPowerPlants,
            lambda: self._auction.bidForCurrentPowerPlant(player, bid),
        )

    def doNotBidForCurrentPowerPlant(
        self, player: PlayerColor
    ) -> RequestError | None:
        return self._handle(
            GamePhase.AuctionPowerPlants,
            lambda: self._auction.doNotBidForCurrentPowerPlant(player),
        )

    def removePowerPlant(
        self, player: PlayerColor, ppn: PowerPlantNumber, resources: list[Resource]
    ) -> RequestError | None:
        return self._handle(
            GamePhase.AuctionPowerPlants,
            lambda: self._auction.removePowerPlant(player, ppn, resources),
        )

    def buyResources(
        self, player: PlayerColor, resources: list[Resource]
    ) -> RequestError | None:
        return self._handle(
            GamePhase.BuyResources,
            lambda: self._buyingResources.buyResources(player, resources),
        )

    def buyHouses(
        self, player: PlayerColor, townNames: list[str]
    ) -> RequestError | None:
        return self._handle(
            GamePhase.BuyHouses,
            lambda: self._buildingHouses.buyHouses(player, townNames),
        )

    def usePowerPlants(
        self,
        player: PlayerColor,
        ppns: list[PowerPlantNumber],
        resourcesToBurn: list[Resource],
    ) -> RequestError | None:
        return self._handle(
            GamePhase.Bureaucracy,
            lambda: self._bureaucracy.usePowerPlants(player, ppns, resourcesToBurn),
        )

    def getState(self) -> str:
        match self._gamePhase:
            case GamePhase.AuctionPowerPlants:
                return self._auction.getState()
            case GamePhase.BuyResources:
                return self._buyingResources.getState()
            case GamePhase.BuyHouses:
                return self._buildingHouses.getState()
            case GamePhase.Bureaucracy:
                return self._bureaucracy.getState()
            case GamePhase.GameEnd:
                ranking = self._order.gameResult(self._bureaucracy.getPoweredTowns())
                return ",".join(c.name for c in ranking)
        return ""
