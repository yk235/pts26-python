"""Factories wiring the collaborative green and blue Power Grid components."""
from __future__ import annotations

from typing import Callable, Mapping, Sequence

from power_grid.game_controller import GameController
from power_grid.game_phases import (
    GAME_END_HOUSES,
    STEP2_HOUSES,
    BuildingHouses,
    Bureaucracy,
    BuyingResources,
    CheckAndBumpStep,
    DeterminePlayerOrder,
)
from power_grid.interfaces import (
    InterfaceAuctionPowerPlants,
    InterfacePowerPlantMarketPhases,
    InterfaceTownsPhases,
)
from power_grid.player_board_facade import PlayerBoardFacade
from power_grid.power_grid_adapter import PowerGridGameAdapter
from power_grid.resource_market import ResourceMarket
from power_grid.resource_pool import ResourcePool
from power_grid.simple_types import PlayerColor, PowerPlant, Resource


DEFAULT_PLANT_LIMIT: dict[int, int] = {2: 4, 3: 3, 4: 3, 5: 3, 6: 3}

AuctionFactory = Callable[
    [Mapping[PlayerColor, PlayerBoardFacade]], InterfaceAuctionPowerPlants
]


def create_player_boards(
    players: Sequence[PlayerColor],
    resource_market: ResourceMarket,
    resource_pool: ResourcePool,
    power_plant_catalog: Mapping[int, PowerPlant],
    plant_limit: int | None = None,
) -> dict[PlayerColor, PlayerBoardFacade]:
    """Create one PlayerBoardFacade per player sharing the given market/pool."""
    assert len(players) in DEFAULT_PLANT_LIMIT
    limit: int = DEFAULT_PLANT_LIMIT[len(players)] if plant_limit is None else plant_limit
    return {
        color: PlayerBoardFacade(
            color=color,
            resource_market=resource_market,
            resource_pool=resource_pool,
            power_plant_catalog=power_plant_catalog,
            plant_limit=limit,
        )
        for color in players
    }


def create_game_controller(  # pylint: disable=too-many-arguments, too-many-positional-arguments, too-many-locals
    players: Sequence[PlayerColor],
    towns: InterfaceTownsPhases,
    power_plant_market: InterfacePowerPlantMarketPhases,
    auction: InterfaceAuctionPowerPlants | AuctionFactory,
    power_plant_catalog: Mapping[int, PowerPlant],
    starting_resources: Sequence[Resource],
    refilling_pattern: Mapping[int, Mapping[Resource, int]],
    resource_pool: ResourcePool | None = None,
) -> GameController:
    """Assemble ResourcePool, ResourceMarket, PlayerBoards, Phases and GameController."""
    assert len(players) in STEP2_HOUSES
    pool: ResourcePool = ResourcePool() if resource_pool is None else resource_pool
    market: ResourceMarket = ResourceMarket(pool, starting_resources, refilling_pattern)
    boards: dict[PlayerColor, PlayerBoardFacade] = create_player_boards(
        players, market, pool, power_plant_catalog
    )
    auction_phase: InterfaceAuctionPowerPlants = (
        auction if isinstance(auction, InterfaceAuctionPowerPlants) else auction(boards)
    )
    order = DeterminePlayerOrder(boards, towns)
    buying_resources = BuyingResources(boards)
    building_houses = BuildingHouses(boards, towns)
    bureaucracy = Bureaucracy(
        boards,
        towns,
        market,
        power_plant_market,
        GAME_END_HOUSES[len(players)],
    )
    step_checker = CheckAndBumpStep(
        towns, market, power_plant_market, STEP2_HOUSES[len(players)]
    )
    return GameController(
        order=order,
        auction=auction_phase,
        buying_resources=buying_resources,
        building_houses=building_houses,
        bureaucracy=bureaucracy,
        step_checker=step_checker,
    )


def create_game_adapter(  # pylint: disable=too-many-arguments, too-many-positional-arguments
    players: Sequence[PlayerColor],
    towns: InterfaceTownsPhases,
    power_plant_market: InterfacePowerPlantMarketPhases,
    auction: InterfaceAuctionPowerPlants | AuctionFactory,
    power_plant_catalog: Mapping[int, PowerPlant],
    starting_resources: Sequence[Resource],
    refilling_pattern: Mapping[int, Mapping[Resource, int]],
    resource_pool: ResourcePool | None = None,
) -> PowerGridGameAdapter:
    """Build a complete game controller wrapped in PowerGridGameAdapter."""
    controller: GameController = create_game_controller(
        players=players,
        towns=towns,
        power_plant_market=power_plant_market,
        auction=auction,
        power_plant_catalog=power_plant_catalog,
        starting_resources=starting_resources,
        refilling_pattern=refilling_pattern,
        resource_pool=resource_pool,
    )
    return PowerGridGameAdapter(controller, players)
