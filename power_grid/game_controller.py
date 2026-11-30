from typing import Callable, List, Optional
from power_grid.simple_types import *
from power_grid.game_phases import *


class GameController:
    _isFirstTurn: bool
    _gamePhase: GamePhase
    _playerOrder: List[PlayerColor]
    _order: DeterminePlayerOrder
    _auction: AuctionPowerPlants
    _buyingResources: BuyingResources
    _buildingHouses: BuildingHouses
    _bureaucracy: Bureaucracy
    _stepChecker: CheckAndBumpStep

    def __init__(self, order: DeterminePlayerOrder, auction: AuctionPowerPlants,
                 buyingResources: BuyingResources, buildingHouses: BuildingHouses,
                 bureaucracy: Bureaucracy, stepChecker: CheckAndBumpStep):
        self._isFirstTurn = True
        self._order = order
        self._auction = auction
        self._buyingResources = buyingResources
        self._buildingHouses = buildingHouses
        self._bureaucracy = bureaucracy
        self._stepChecker = stepChecker

        # Randomly ordering players for the first time with game phase initialization
        self._playerOrder = self._order.reorder()
        self._begin(GamePhase.AuctionPowerPlants, self._auction)

    # Changing the current phase
    def _begin(self, phase: GamePhase, phase_handle: DeterminePlayerOrder | AuctionPowerPlants | BuyingResources | BuildingHouses | Bureaucracy) -> None:
        self._gamePhase = phase
        phase_handle.startPhase(self._playerOrder)

    def _progressPhase(self) -> None:
        match self._gamePhase:
            case GamePhase.AuctionPowerPlants:
                if self._isFirstTurn:
                    self._playerOrder = self._order.reorder()
                self._stepChecker.checkAndBumpToStep3()  # Step 3 card drawn in auction
                self._begin(GamePhase.BuyResources, self._buyingResources)
            case GamePhase.BuyResources:
                self._begin(GamePhase.BuyHouses, self._buildingHouses)
            case GamePhase.BuyHouses:
                self._stepChecker.checkAndBumpToStep2()
                self._begin(GamePhase.Bureaucracy, self._bureaucracy)
            case GamePhase.Bureaucracy:
                # GameEnds is handled in _handle, so this means a new round
                self._isFirstTurn = False
                self._stepChecker.checkAndBumpToStep3()  # Step 3 card drawn in phase 5
                self._playerOrder = self._order.reorder()  # Phase 1
                self._begin(GamePhase.AuctionPowerPlants, self._auction)
            case GamePhase.GameEnd:
                pass

    def _handle(self, expected: GamePhase,
                call: Callable[[], PhaseStatus | RequestError]) -> Optional[RequestError]:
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

    # Game phases handling
    def selectPowerPlantToBid(self, player: PlayerColor, ppn: PowerPlantNumber, firstBid: int) -> Optional[RequestError]:
        return self._handle(GamePhase.AuctionPowerPlants, lambda: self._auction.selectPowerPlantToBid(player, ppn, firstBid))

    def doNotWantPowerPlant(self, player: PlayerColor) -> Optional[RequestError]:
        return self._handle(GamePhase.AuctionPowerPlants, lambda: self._auction.doNotWantPowerPlant(player))

    def bidForCurrentPowerPlant(self, player: PlayerColor, bid: int) -> Optional[RequestError]:
        return self._handle(GamePhase.AuctionPowerPlants, lambda: self._auction.bidForCurrentPowerPlant(player, bid))

    def doNotBidForCurrentPowerPlant(self, player: PlayerColor) -> Optional[RequestError]:
        return self._handle(GamePhase.AuctionPowerPlants, lambda: self._auction.doNotBidForCurrentPowerPlant(player))

    def removePowerPlant(self, player: PlayerColor, ppn: PowerPlantNumber, resources: List[Resource]) -> Optional[RequestError]:
        return self._handle(GamePhase.AuctionPowerPlants, lambda: self._auction.removePowerPlant(player, ppn, resources))

    def buyResources(self, player: PlayerColor, removedResources: List[Resource]) -> Optional[RequestError]:
        return self._handle(GamePhase.BuyResources, lambda: self._buyingResources.buyResources(player, removedResources))

    def buyHouses(self, player: PlayerColor, townNames: List[str]) -> Optional[RequestError]:
        return self._handle(GamePhase.BuyHouses, lambda: self._buildingHouses.buyHouses(player, townNames))

    def usePowerPlants(self, player: PlayerColor, ppns: List[PowerPlantNumber], resourcesToBurn: List[Resource]) -> Optional[RequestError]:
        return self._handle(GamePhase.Bureaucracy, lambda: self._bureaucracy.usePowerPlants(player, ppns, resourcesToBurn))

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
                return ",".join(c.name for c in self._order.gameResult())
        return ""
