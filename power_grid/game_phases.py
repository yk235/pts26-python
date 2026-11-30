# pylint: disable=invalid-name
"""Game phases of Power Grid.

Method names follow the UML diagram (camelCase), so that GameController can
call them directly. The phases depend only on the interfaces from
power_grid.phase_interfaces.
"""
from __future__ import annotations
import json
from typing import Mapping, Sequence
from power_grid.simple_types import (
    PlayerColor, PhaseStatus, PowerPlantNumber, RequestError, Resource)
from power_grid.phase_interfaces import (
    InterfaceAuctionPowerPlants,
    InterfaceBuildingHouses,
    InterfaceBureaucracy,
    InterfaceBuyingResources,
    InterfaceCheckAndBumpStep,
    InterfaceDeterminePlayerOrder,
    InterfacePhase,
    InterfacePlayerBoardPhases,
    InterfacePowerPlantMarketPhases,
    InterfaceResourceMarketPhases,
    InterfaceTownsPhases,
)

# number of players -> number of houses that triggers step 2 / game end
STEP2_HOUSES: dict[int, int] = {2: 10, 3: 7, 4: 7, 5: 7, 6: 6}
GAME_END_HOUSES: dict[int, int] = {2: 21, 3: 17, 4: 17, 5: 15, 6: 14}


def _check_players(players: Mapping[PlayerColor, InterfacePlayerBoardPhases],
                   player_order: Sequence[PlayerColor]) -> None:
    assert len(set(player_order)) == len(player_order)
    assert all(player in players for player in player_order)


class AuctionPowerPlants(InterfaceAuctionPowerPlants):  # pylint: disable=unused-argument
    """Stub only. Implemented individually (red class)."""
    _isFirstRound: bool

    def __init__(self) -> None:
        self._isFirstRound = True

    def startPhase(self, playerOrder: list[PlayerColor]) -> None:
        pass

    def selectPowerPlantToBid(self, player: PlayerColor, ppn: PowerPlantNumber,
                              firstBid: int) -> PhaseStatus | RequestError:
        return RequestError("Not implemented")

    def doNotWantPowerPlant(self, player: PlayerColor) -> PhaseStatus | RequestError:
        return RequestError("Not implemented")

    def bidForCurrentPowerPlant(self, player: PlayerColor,
                                bid: int) -> PhaseStatus | RequestError:
        return RequestError("Not implemented")

    def doNotBidForCurrentPowerPlant(self, player: PlayerColor) -> PhaseStatus | RequestError:
        return RequestError("Not implemented")

    def removePowerPlant(self, player: PlayerColor, ppn: PowerPlantNumber,
                         resources: list[Resource]) -> PhaseStatus | RequestError:
        return RequestError("Not implemented")

    def getState(self) -> str:
        return ""


class DeterminePlayerOrder(InterfaceDeterminePlayerOrder):
    """Phase 1 of a turn and the final ranking of the players."""
    _players: Mapping[PlayerColor, InterfacePlayerBoardPhases]
    _towns: InterfaceTownsPhases

    def __init__(self, players: Mapping[PlayerColor, InterfacePlayerBoardPhases],
                 towns: InterfaceTownsPhases) -> None:
        self._players = players
        self._towns = towns

    def _best_power_plant(self, player: PlayerColor) -> int:
        best = self._players[player].best_power_plant_number()
        return 0 if best is None else best.number

    def reorder(self) -> list[PlayerColor]:
        """Most houses first; ties are broken by the best power plant."""
        return sorted(self._players, key=lambda p: (
            -self._towns.get_number_of_houses(p), -self._best_power_plant(p)))

    def gameResult(self, poweredTowns: Mapping[PlayerColor, int]) -> list[PlayerColor]:
        """Players ordered from the winner: most powered towns in the last
        turn, then most money, then most houses."""
        return sorted(self._players, key=lambda p: (
            -poweredTowns.get(p, 0),
            -self._players[p].outstanding_money(),
            -self._towns.get_number_of_houses(p)))


class _SequentialPhase(InterfacePhase):
    """Common part of the phases where players act one by one."""
    _players: Mapping[PlayerColor, InterfacePlayerBoardPhases]
    _order: list[PlayerColor]
    _current: int
    _name: str

    def __init__(self, players: Mapping[PlayerColor, InterfacePlayerBoardPhases],
                 name: str) -> None:
        self._players = players
        self._order = []
        self._current = 0
        self._name = name

    def startPhase(self, playerOrder: list[PlayerColor]) -> None:
        """playerOrder is the normal order, players act in reverse order."""
        _check_players(self._players, playerOrder)
        self._order = list(reversed(playerOrder))
        self._current = 0

    def _check_turn(self, player: PlayerColor) -> RequestError | None:
        if self._current >= len(self._order):
            return RequestError("Phase is not running")
        if self._order[self._current] != player:
            return RequestError(f"It is not {player.name}'s turn")
        return None

    def _next_player(self) -> PhaseStatus:
        self._current += 1
        if self._current >= len(self._order):
            return PhaseStatus.PhaseEnds
        return PhaseStatus.PhaseContinues

    def getState(self) -> str:
        current = (self._order[self._current].name
                   if self._current < len(self._order) else None)
        return json.dumps({
            "phase": self._name,
            "order": [p.name for p in self._order],
            "currentPlayer": current,
        })


class BuyingResources(_SequentialPhase, InterfaceBuyingResources):
    """Phase 3: players buy resources in reverse player order."""

    def __init__(self, players: Mapping[PlayerColor, InterfacePlayerBoardPhases]) -> None:
        super().__init__(players, "BuyResources")

    def buyResources(self, player: PlayerColor,
                     resources: list[Resource]) -> PhaseStatus | RequestError:
        """Buy all given resources at once. Empty list means passing."""
        error = self._check_turn(player)
        if error is not None:
            return error
        if resources:
            error = self._players[player].buy_resources(resources)
            if error is not None:
                return error
        return self._next_player()


class BuildingHouses(_SequentialPhase, InterfaceBuildingHouses):
    """Phase 4: players build houses in reverse player order."""
    _towns: InterfaceTownsPhases

    def __init__(self, players: Mapping[PlayerColor, InterfacePlayerBoardPhases],
                 towns: InterfaceTownsPhases) -> None:
        super().__init__(players, "BuyHouses")
        self._towns = towns

    def buyHouses(self, player: PlayerColor,
                  townNames: list[str]) -> PhaseStatus | RequestError:
        """Build houses in all given towns. Empty list means passing."""
        error = self._check_turn(player)
        if error is not None:
            return error
        if townNames:
            board = self._players[player]
            price = self._towns.buy_houses(
                player, townNames, board.outstanding_money())
            if isinstance(price, RequestError):
                return price
            board.spend_money(price)
        return self._next_player()


class Bureaucracy(InterfaceBureaucracy):  # pylint: disable=too-many-arguments,too-many-positional-arguments
    """Phase 5: players power towns (in any order) and get paid, then the
    markets are prepared for the next turn."""
    _players: Mapping[PlayerColor, InterfacePlayerBoardPhases]
    _towns: InterfaceTownsPhases
    _resource_market: InterfaceResourceMarketPhases
    _power_plant_market: InterfacePowerPlantMarketPhases
    _game_end_houses: int
    _waiting: list[PlayerColor]
    _powered: dict[PlayerColor, int]

    def __init__(self, players: Mapping[PlayerColor, InterfacePlayerBoardPhases],
                 towns: InterfaceTownsPhases,
                 resource_market: InterfaceResourceMarketPhases,
                 power_plant_market: InterfacePowerPlantMarketPhases,
                 game_end_houses: int | None = None) -> None:
        self._players = players
        self._towns = towns
        self._resource_market = resource_market
        self._power_plant_market = power_plant_market
        if game_end_houses is None:
            assert len(players) in GAME_END_HOUSES
            self._game_end_houses = GAME_END_HOUSES[len(players)]
        else:
            self._game_end_houses = game_end_houses
        self._waiting = []
        self._powered = {}

    def startPhase(self, playerOrder: list[PlayerColor]) -> None:
        _check_players(self._players, playerOrder)
        self._waiting = list(playerOrder)
        self._powered = {}

    def usePowerPlants(self, player: PlayerColor, ppns: list[PowerPlantNumber],
                       resourcesToBurn: list[Resource]) -> PhaseStatus | RequestError:
        """Empty ppns means the player powers nothing (still gets paid for 0)."""
        if player not in self._waiting:
            return RequestError(f"{player.name} can not use power plants now")
        board = self._players[player]
        supplied = 0
        if ppns:
            result = board.use_power_plants(player, ppns, resourcesToBurn)
            if isinstance(result, RequestError):
                return result
            supplied = result
        elif resourcesToBurn:
            return RequestError("No power plant selected")
        powered = min(supplied, self._towns.get_number_of_houses(player))
        board.receive_money(min(powered, 20))
        self._powered[player] = powered
        self._waiting.remove(player)
        if self._waiting:
            return PhaseStatus.PhaseContinues
        if self._towns.get_max_number_of_houses() >= self._game_end_houses:
            return PhaseStatus.GameEnds
        self._resource_market.refill()
        self._power_plant_market.prepare_next_turn()
        return PhaseStatus.PhaseEnds

    def getPoweredTowns(self) -> dict[PlayerColor, int]:
        """Towns powered by each player in this phase (used for gameResult)."""
        return dict(self._powered)

    def getState(self) -> str:
        return json.dumps({
            "phase": "Bureaucracy",
            "waiting": [p.name for p in self._waiting],
            "powered": {p.name: n for p, n in self._powered.items()},
        })


class CheckAndBumpStep(InterfaceCheckAndBumpStep):
    """Keeps track of the game step and starts steps 2 and 3."""
    _step: int
    _towns: InterfaceTownsPhases
    _resource_market: InterfaceResourceMarketPhases
    _power_plant_market: InterfacePowerPlantMarketPhases
    _step2_houses: int

    def __init__(self, towns: InterfaceTownsPhases,
                 resource_market: InterfaceResourceMarketPhases,
                 power_plant_market: InterfacePowerPlantMarketPhases,
                 step2_houses: int, step: int = 1) -> None:
        assert 1 <= step <= 3
        self._step = step
        self._towns = towns
        self._resource_market = resource_market
        self._power_plant_market = power_plant_market
        self._step2_houses = step2_houses

    def getStep(self) -> int:
        return self._step

    def _startStep2(self) -> None:
        self._step = 2
        self._towns.start_step2()
        self._resource_market.start_step2()

    def _startStep3(self) -> None:
        self._step = 3
        self._towns.start_step3()
        self._resource_market.start_step3()
        self._power_plant_market.start_step3()

    def checkAndBumpToStep2(self) -> bool:
        """Call after building houses. Returns True if step 2 started."""
        if self._step == 1 and \
                self._towns.get_max_number_of_houses() >= self._step2_houses:
            self._startStep2()
            return True
        return False

    def checkAndBumpToStep3(self) -> bool:
        """Call when the power plant market may have drawn the step 3 card.
        Returns True if step 3 started."""
        if self._step < 3 and self._power_plant_market.is_step3_start():
            self._startStep3()
            return True
        return False
