from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from collections.abc import Sequence

class Resource(Enum):
    COAL = 1
    OIL = 2
    GARBAGE = 3
    URANIUM = 4

    @staticmethod
    def resource_list_to_dict(resource_list: Sequence[Resource]) -> dict[Resource, int]:
        init_dict: dict[Resource, int] = {
            Resource.COAL: 0,
            Resource.OIL: 0,
            Resource.GARBAGE: 0,
            Resource.URANIUM: 0
        }

        resource: Resource
        for resource in resource_list:
            init_dict[resource] += 1

        return init_dict

    @staticmethod
    def resource_dict_to_list(resource_dict: dict[Resource, int]) -> list[Resource]:
        res = []
        k: Resource
        v: int
        for k, v in resource_dict.items():
            for i in range(v):
                res.append(k)

        return res

    @staticmethod
    def resource_to_string(resource: Resource | None) -> str:
        match resource:
            case Resource.COAL:
                return "coal"
            case Resource.OIL:
                return "oil"
            case Resource.GARBAGE:
                return "garbage"
            case Resource.URANIUM:
                return "uranium"
            case None:
                return "none"

class PlayerColor(Enum):
    RED = 1
    YELLOW = 2
    BLUE = 3
    GREEN = 4
    PURPLE = 5
    BLACK = 6

class PhaseStatus(Enum):
    PhaseContinues = 1
    PhaseEnds = 2
    GameEnds = 3

class GamePhase(Enum):
    DeterminePlayerOrder = 0 # UML diagram doesn't have it, temporarily kept for consistency with game rules
    AuctionPowerPlants = 1
    BuyResources = 2
    BuyHouses = 3
    Bureaucracy = 4
    GameEnd = 5

@dataclass
class PowerPlantNumber:
    number: int

@dataclass
class PowerPlant:
    number: PowerPlantNumber
    acceptedResources: list[Resource]
    resourceAmount: int
    numberOfCities: int

@dataclass
class RequestError:
    description: str

@dataclass
class SerializedGameState:
    state: str