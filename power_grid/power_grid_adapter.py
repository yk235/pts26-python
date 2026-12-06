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

    def _to_color(self, player_id: int) -> PlayerColor | RequestError:
        if not 0 <= player_id < len(self._players):
            return RequestError(f"Incorrect player id {player_id}")
        return self._players[player_id]

    def _to_resources(self, encoded: str) -> list[Resource] | RequestError:
        result: list[Resource] = []
        for ch in encoded:
            if ch not in self._RESOURCE_CODES:
                return RequestError(f"Unknown resource code '{ch}'")
            result.append(self._RESOURCE_CODES[ch])
        return result

    def _execute(
        self,
        player_id: int,
        action: Callable[[PlayerColor], RequestError | None],
    ) -> SerializedGameState | RequestError:
        color = self._to_color(player_id)
        if isinstance(color, RequestError):
            return color
        error = action(color)
        if error is not None:
            return error
        return SerializedGameState(self._controller.get_state())

    def select_power_plant_to_bid(
        self, player_id: int, power_plant_number: int, first_bid: int
    ) -> SerializedGameState | RequestError:
        return self._execute(
            player_id,
            lambda p: self._controller.select_power_plant_to_bid(
                p, PowerPlantNumber(power_plant_number), first_bid
            ),
        )

    def do_not_want_power_plant(
        self, player_id: int
    ) -> SerializedGameState | RequestError:
        return self._execute(
            player_id,
            lambda p: self._controller.do_not_want_power_plant(p),  # pylint: disable=unnecessary-lambda
        )

    def bid_for_current_power_plant(
        self, player_id: int, bid: int
    ) -> SerializedGameState | RequestError:
        return self._execute(
            player_id,
            lambda p: self._controller.bid_for_current_power_plant(p, bid),
        )

    def do_not_bid_for_current_power_plant(
        self, player_id: int
    ) -> SerializedGameState | RequestError:
        return self._execute(
            player_id,
            lambda p: self._controller.do_not_bid_for_current_power_plant(p),  # pylint: disable=unnecessary-lambda
        )

    def remove_power_plant(
        self, player_id: int, power_plant_number: int, removed_resources: str
    ) -> SerializedGameState | RequestError:
        resources = self._to_resources(removed_resources)
        if not isinstance(resources, RequestError):
            resources_non_union: list[Resource] = resources
            return self._execute(
                player_id,
                lambda p: self._controller.remove_power_plant(
                    p, PowerPlantNumber(power_plant_number), resources_non_union
                ),
            )
        return resources

    def buy_resources(
        self, player_id: int, resources: str
    ) -> SerializedGameState | RequestError:
        parsed = self._to_resources(resources)
        if not isinstance(parsed, RequestError):
            parsed_non_union: list[Resource] = parsed
            return self._execute(
                player_id,
                lambda p: self._controller.buy_resources(p, parsed_non_union),
            )
        return parsed

    def buy_houses(
        self, player_id: int, town_names: list[str]
    ) -> SerializedGameState | RequestError:
        return self._execute(
            player_id,
            lambda p: self._controller.buy_houses(p, town_names),
        )

    def use_power_plants(
        self, player_id: int, power_plant_numbers: list[int], resources_to_burn: str
    ) -> SerializedGameState | RequestError:
        resources = self._to_resources(resources_to_burn)
        if isinstance(resources, RequestError):
            return resources
        ppns = [PowerPlantNumber(n) for n in power_plant_numbers]
        resources_non_union: list[Resource] = resources
        return self._execute(
            player_id,
            lambda p: self._controller.use_power_plants(p, ppns, resources_non_union),
        )
