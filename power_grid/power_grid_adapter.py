from typing import Callable, List, Optional
from power_grid.simple_types import *
from power_grid.game_controller import GameController

class PowerGridGameAdapter:
    """Converts external types (int ids, resource strings) to internal ones."""
    _controller: GameController
    _players: List[PlayerColor]

    _RESOURCE_CODES: dict[str, Resource] = {
        "C": Resource.Coal,
        "O": Resource.Oil,
        "G": Resource.Garbage,
        "U": Resource.Uranium,
    }

    def __init__(self, controller: GameController, players: List[PlayerColor]):
        self._controller = controller
        self._players = players

    def _toColor(self, playerId: int) -> PlayerColor | RequestError:
        if not (0 <= playerId and playerId < len(self._players)):
            return RequestError(f"Incorrect player id {playerId}")
        return self._players[playerId]

    def _toResources(self, encoded: str) -> List[Resource] | RequestError:
        result: List[Resource] = []
        for ch in encoded:
            if ch not in self._RESOURCE_CODES:
                return RequestError(f"Unknown resource code '{ch}'")
            result.append(self._RESOURCE_CODES[ch])
        return result

    def _execute(self, playerId: int, action: Callable[[PlayerColor], Optional[RequestError]]) -> SerializedGameState | RequestError:
        color = self._toColor(playerId)
        if isinstance(color, RequestError):
            return color
        error = action(color)
        if error is not None:
            return error
        return SerializedGameState(self._controller.getState())

    def selectPowerPlantToBid(self, playerId: int, powerPlantNumber: int, firstBid: int) -> SerializedGameState | RequestError:
        return self._execute(playerId, lambda p: self._controller.selectPowerPlantToBid(p, PowerPlantNumber(powerPlantNumber), firstBid))

    def doNotWantPowerPlant(self, playerId: int) -> SerializedGameState | RequestError:
        return self._execute(playerId, lambda p: self._controller.doNotWantPowerPlant(p))

    def bidForCurrentPowerPlant(self, playerId: int, bid: int) -> SerializedGameState | RequestError:
        return self._execute(playerId, lambda p: self._controller.bidForCurrentPowerPlant(p, bid))

    def doNotBidForCurrentPowerPlant(self, playerId: int) -> SerializedGameState | RequestError:
        return self._execute(playerId, lambda p: self._controller.doNotBidForCurrentPowerPlant(p))

    def removePowerPlant(self, playerId: int, powerPlantNumber: int, removedResources: str) -> SerializedGameState | RequestError:
        resources = self._toResources(removedResources)
        if isinstance(resources, RequestError):
            return resources
        return self._execute(playerId, lambda p: self._controller.removePowerPlant(p, PowerPlantNumber(powerPlantNumber), resources))

    def buyResources(self, playerId: int, resources: str) -> SerializedGameState | RequestError:
        parsed = self._toResources(resources)
        if isinstance(parsed, RequestError):
            return parsed
        return self._execute(playerId, lambda p: self._controller.buyResources(p, parsed))

    def buyHouses(self, playerId: int, townNames: List[str]) -> SerializedGameState | RequestError:
        return self._execute(playerId, lambda p: self._controller.buyHouses(p, townNames))

    def usePowerPlants(self, playerId: int, powerPlantNumbers: List[int], resourcesToBurn: str) -> SerializedGameState | RequestError:
        resources = self._toResources(resourcesToBurn)
        if isinstance(resources, RequestError):
            return resources
        ppns = [PowerPlantNumber(n) for n in powerPlantNumbers]
        return self._execute(playerId, lambda p: self._controller.usePowerPlants(p, ppns, resources))