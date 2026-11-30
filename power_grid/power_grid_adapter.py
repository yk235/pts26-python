# pylint: disable=invalid-name
"""Adapter converting external primitive types into internal Power Grid types."""
from __future__ import annotations
from typing import Callable, Sequence
from power_grid.interfaces import (
    InterfaceGameController,
    PowerGridRulesGameInterface,
)
from power_grid.simple_types import (
    PlayerColor,
    PowerPlantNumber,
    RequestError,
    Resource,
    SerializedGameState,
)


class PowerGridGameAdapter(PowerGridRulesGameInterface):
    _controller: InterfaceGameController
    _players: list[PlayerColor]

    _RESOURCE_CODES: dict[str, Resource] = {
        "C": Resource.COAL,
        "O": Resource.OIL,
        "G": Resource.GARBAGE,
        "U": Resource.URANIUM,
    }

    def __init__(
        self, controller: InterfaceGameController, players: Sequence[PlayerColor]
    ) -> None:
        self._controller = controller
        self._players = list(players)

    def _toColor(self, playerId: int) -> PlayerColor | RequestError:
        if not 0 <= playerId < len(self._players):
            return RequestError(f"Incorrect player id {playerId}")
        return self._players[playerId]

    def _toResources(self, encoded: str) -> list[Resource] | RequestError:
        result: list[Resource] = []
        for ch in encoded:
            if ch not in self._RESOURCE_CODES:
                return RequestError(f"Unknown resource code '{ch}'")
            result.append(self._RESOURCE_CODES[ch])
        return result

    def _execute(
        self,
        playerId: int,
        action: Callable[[PlayerColor], RequestError | None],
    ) -> SerializedGameState | RequestError:
        color = self._toColor(playerId)
        if isinstance(color, RequestError):
            return color
        error = action(color)
        if error is not None:
            return error
        return SerializedGameState(self._controller.getState())

    def selectPowerPlantToBid(
        self, playerId: int, powerPlantNumber: int, firstBid: int
    ) -> SerializedGameState | RequestError:
        return self._execute(
            playerId,
            lambda p: self._controller.selectPowerPlantToBid(
                p, PowerPlantNumber(powerPlantNumber), firstBid
            ),
        )

    def doNotWantPowerPlant(
        self, playerId: int
    ) -> SerializedGameState | RequestError:
        return self._execute(
            playerId,
            lambda p: self._controller.doNotWantPowerPlant(p),  # pylint: disable=unnecessary-lambda
        )

    def bidForCurrentPowerPlant(
        self, playerId: int, bid: int
    ) -> SerializedGameState | RequestError:
        return self._execute(
            playerId,
            lambda p: self._controller.bidForCurrentPowerPlant(p, bid),
        )

    def doNotBidForCurrentPowerPlant(
        self, playerId: int
    ) -> SerializedGameState | RequestError:
        return self._execute(
            playerId,
            lambda p: self._controller.doNotBidForCurrentPowerPlant(p),  # pylint: disable=unnecessary-lambda
        )

    def removePowerPlant(
        self, playerId: int, powerPlantNumber: int, removedResources: str
    ) -> SerializedGameState | RequestError:
        resources = self._toResources(removedResources)
        if isinstance(resources, RequestError):
            return resources
        return self._execute(
            playerId,
            lambda p: self._controller.removePowerPlant(
                p, PowerPlantNumber(powerPlantNumber), resources
            ),
        )

    def buyResources(
        self, playerId: int, resources: str
    ) -> SerializedGameState | RequestError:
        parsed = self._toResources(resources)
        if isinstance(parsed, RequestError):
            return parsed
        return self._execute(
            playerId,
            lambda p: self._controller.buyResources(p, parsed),
        )

    def buyHouses(
        self, playerId: int, townNames: list[str]
    ) -> SerializedGameState | RequestError:
        return self._execute(
            playerId,
            lambda p: self._controller.buyHouses(p, townNames),
        )

    def usePowerPlants(
        self, playerId: int, powerPlantNumbers: list[int], resourcesToBurn: str
    ) -> SerializedGameState | RequestError:
        resources = self._toResources(resourcesToBurn)
        if isinstance(resources, RequestError):
            return resources
        ppns = [PowerPlantNumber(n) for n in powerPlantNumbers]
        return self._execute(
            playerId,
            lambda p: self._controller.usePowerPlants(p, ppns, resources),
        )
