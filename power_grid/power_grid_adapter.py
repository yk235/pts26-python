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

    def _to_color(self, playerId: int) -> PlayerColor | RequestError:
        if not 0 <= playerId < len(self._players):
            return RequestError(f"Incorrect player id {playerId}")
        return self._players[playerId]

    def _to_resources(self, encoded: str) -> list[Resource] | RequestError:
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
        color = self._to_color(playerId)
        if isinstance(color, RequestError):
            return color
        error = action(color)
        if error is not None:
            return error
        return SerializedGameState(self._controller.get_state())

    def select_power_plant_to_bid(
        self, playerId: int, powerPlantNumber: int, firstBid: int
    ) -> SerializedGameState | RequestError:
        return self._execute(
            playerId,
            lambda p: self._controller.select_power_plant_to_bid(
                p, PowerPlantNumber(powerPlantNumber), firstBid
            ),
        )

    def do_not_want_power_plant(
        self, playerId: int
    ) -> SerializedGameState | RequestError:
        return self._execute(
            playerId,
            lambda p: self._controller.do_not_want_power_plant(p),  # pylint: disable=unnecessary-lambda
        )

    def bid_for_current_power_plant(
        self, playerId: int, bid: int
    ) -> SerializedGameState | RequestError:
        return self._execute(
            playerId,
            lambda p: self._controller.bid_for_current_power_plant(p, bid),
        )

    def do_not_bid_for_current_power_plant(
        self, playerId: int
    ) -> SerializedGameState | RequestError:
        return self._execute(
            playerId,
            lambda p: self._controller.do_not_bid_for_current_power_plant(p),  # pylint: disable=unnecessary-lambda
        )

    def remove_power_plant(
        self, playerId: int, powerPlantNumber: int, removedResources: str
    ) -> SerializedGameState | RequestError:
        resources = self._to_resources(removedResources)
        if not isinstance(resources, RequestError):
            resources_non_union: list[Resource] = resources
            return self._execute(
                playerId,
                lambda p: self._controller.remove_power_plant(
                    p, PowerPlantNumber(powerPlantNumber), resources_non_union
                ),
            )
        return resources

    def buy_resources(
        self, playerId: int, resources: str
    ) -> SerializedGameState | RequestError:
        parsed = self._to_resources(resources)
        if not isinstance(parsed, RequestError):
            parsed_non_union: list[Resource] = parsed
            return self._execute(
                playerId,
                lambda p: self._controller.buy_resources(p, parsed_non_union),
            )
        return parsed

    def buy_houses(
        self, playerId: int, townNames: list[str]
    ) -> SerializedGameState | RequestError:
        return self._execute(
            playerId,
            lambda p: self._controller.buy_houses(p, townNames),
        )

    def use_power_plants(
        self, playerId: int, powerPlantNumbers: list[int], resourcesToBurn: str
    ) -> SerializedGameState | RequestError:
        resources = self._to_resources(resourcesToBurn)
        if isinstance(resources, RequestError):
            return resources
        ppns = [PowerPlantNumber(n) for n in powerPlantNumbers]
        resources_non_union: list[Resource] = resources
        return self._execute(
            playerId,
            lambda p: self._controller.use_power_plants(p, ppns, resources_non_union),
        )
