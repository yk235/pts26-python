"""Power plant market (red class).

The market holds the power plants that can be bought (the *current market*,
the four cheapest plants) and the ones that are coming (the *future market*),
together with the plant stack, the discount token and the game step.

Randomness is injected: the constructor receives the already arranged market
and stack, and a ``shuffle`` function, so tests can use fixed stacks and a
fake shuffler. ``PowerPlantMarket.new_game`` does the real random set-up.
"""
from __future__ import annotations

import json
import random
from typing import Callable, Sequence

from power_grid.interfaces import (
    InterfacePowerPlantMarketAuction,
    InterfacePowerPlantMarketPhases,
)
from power_grid.simple_types import PowerPlant, PowerPlantNumber, RequestError

Shuffler = Callable[[list[PowerPlant]], None]

CURRENT_MARKET_SIZE: int = 4
START_MARKET_SIZE: int = 8
HIGHEST_PLUG_NUMBER: int = 15  # plants 3-15 have a plug on the back


def _number(plant: PowerPlant) -> int:
    return plant.number.number


class PowerPlantMarket(InterfacePowerPlantMarketPhases, InterfacePowerPlantMarketAuction):
    """Market, plant stack and discount token.

    ``market`` holds all plants of current and future market (any order).
    ``deck`` is the stack above the Step 3 card, the first item is the top.
    ``deck_below_step3`` is the part of the stack below the Step 3 card.
    """
    _market: list[PowerPlant]
    _deck: list[PowerPlant]
    _deck_below_step3: list[PowerPlant]
    _step: int
    _step3_card_drawn: bool
    _discounted: bool
    _shuffle: Shuffler

    def __init__(  # pylint: disable=too-many-arguments, too-many-positional-arguments
        self,
        market: Sequence[PowerPlant],
        deck: Sequence[PowerPlant],
        deck_below_step3: Sequence[PowerPlant] = (),
        step: int = 1,
        discounted: bool = True,
        shuffle: Shuffler | None = None,
        step3_card_drawn: bool = False,
    ) -> None:
        assert 1 <= step <= 3
        self._market = sorted(market, key=_number)
        self._deck = list(deck)
        self._deck_below_step3 = list(deck_below_step3)
        self._step = step
        self._step3_card_drawn = step3_card_drawn
        self._discounted = discounted
        self._shuffle = random.shuffle
        if shuffle is not None:
            self._shuffle = shuffle

    @classmethod
    def new_game(
        cls,
        plants: Sequence[PowerPlant],
        removed_plugs: int = 0,
        removed_sockets: int = 0,
        shuffle: Shuffler | None = None,
    ) -> PowerPlantMarket:
        """Prepare a new game as described in the rules (steps 8 and 9).

        ``plants`` are all power plants of the game, ``removed_plugs`` and
        ``removed_sockets`` is how many random plants are removed from the
        game before it starts (depends on the number of players).
        """
        do_shuffle: Shuffler = random.shuffle
        if shuffle is not None:
            do_shuffle = shuffle
        plugs: list[PowerPlant] = [p for p in plants if _number(p) <= HIGHEST_PLUG_NUMBER]
        sockets: list[PowerPlant] = [p for p in plants if _number(p) > HIGHEST_PLUG_NUMBER]
        assert len(plugs) > START_MARKET_SIZE
        do_shuffle(plugs)
        market: list[PowerPlant] = plugs[:START_MARKET_SIZE]
        reserved: PowerPlant = plugs[START_MARKET_SIZE]
        remaining: list[PowerPlant] = plugs[START_MARKET_SIZE + 1:][removed_plugs:]
        do_shuffle(sockets)
        remaining += sockets[removed_sockets:]
        do_shuffle(remaining)
        return cls(market, [reserved] + remaining, shuffle=do_shuffle)

    # ----- views -----

    def current_market(self) -> list[PowerPlant]:
        """Plants that can be auctioned (all of them in Step 3)."""
        if self._step == 3:
            return list(self._market)
        return self._market[:CURRENT_MARKET_SIZE]

    def future_market(self) -> list[PowerPlant]:
        if self._step == 3:
            return []
        return self._market[CURRENT_MARKET_SIZE:]

    def discounted_power_plant(self) -> PowerPlantNumber | None:
        if self._discounted and self._market:
            return self._market[0].number
        return None

    # ----- auction -----

    def can_take_power_plant(self, ppn: PowerPlantNumber, price: int) -> RequestError | None:
        plant: PowerPlant | None = self._find_in_current_market(ppn)
        if plant is None:
            return RequestError(f"Power plant {ppn.number} is not in the current market")
        minimum: int = 1 if self._is_discounted(plant) else _number(plant)
        if price < minimum:
            return RequestError(
                f"The minimum bid for power plant {ppn.number} is {minimum}")
        return None

    def take_power_plant(self, ppn: PowerPlantNumber) -> PowerPlant:
        plant: PowerPlant | None = self._find_in_current_market(ppn)
        assert plant is not None
        if self._is_discounted(plant):
            self._discounted = False
        self._market.remove(plant)
        self._add_replacement()
        return plant

    def remove_discounted_power_plant(self) -> None:
        """End of the auction: a discounted plant nobody bought is removed."""
        if not self._discounted:
            return
        self._discounted = False
        if self._market:
            self._market.pop(0)
            self._add_replacement()

    # ----- steps and turns -----

    def prepare_next_turn(self) -> None:
        """Phase 5, part 3: update the market and place the discount token."""
        self._discounted = False
        if self._step < 3:
            if len(self._market) > CURRENT_MARKET_SIZE:
                self._deck_below_step3.append(self._market.pop())
                self._add_replacement()
        elif self._market:
            self._market.pop(0)
            self._add_replacement()
        self._discounted = bool(self._market)

    def is_step3_start(self) -> bool:
        return self._step3_card_drawn and self._step < 3

    def start_step2(self) -> None:
        assert self._step == 1
        self._step = 2
        if self._market:
            self._market.pop(0)
            self._add_replacement()

    def start_step3(self) -> None:
        assert self._step < 3
        self._step = 3
        if self._market:
            self._market.pop(0)  # no replacement, the Step 3 card is removed as well

    def to_string(self) -> str:
        discounted: PowerPlantNumber | None = self.discounted_power_plant()
        return json.dumps({
            "step": self._step,
            "currentMarket": [_number(p) for p in self.current_market()],
            "futureMarket": [_number(p) for p in self.future_market()],
            "discountedPowerPlant": None if discounted is None else discounted.number,
            "step3CardDrawn": self._step3_card_drawn,
            "stackSize": len(self._deck),
        })

    # ----- helpers -----

    def _find_in_current_market(self, ppn: PowerPlantNumber) -> PowerPlant | None:
        for plant in self.current_market():
            if plant.number == ppn:
                return plant
        return None

    def _is_discounted(self, plant: PowerPlant) -> bool:
        return self._discounted and bool(self._market) and plant == self._market[0]

    def _draw(self) -> PowerPlant | None:
        """Top plant of the stack. None if the Step 3 card was drawn (it takes
        the place of the plant) or if the stack is exhausted."""
        if self._deck:
            return self._deck.pop(0)
        if self._step == 3 or self._step3_card_drawn:
            return None
        self._step3_card_drawn = True
        self._shuffle(self._deck_below_step3)
        self._deck = self._deck_below_step3
        self._deck_below_step3 = []
        return None

    def _add_replacement(self) -> None:
        """Draw a plant into the market. A plant cheaper than the discounted
        one is removed from the game together with the discount token and
        another one is drawn."""
        while True:
            plant: PowerPlant | None = self._draw()
            if plant is None:
                return
            if self._discounted and self._market and _number(plant) < _number(self._market[0]):
                self._discounted = False
                continue
            self._market.append(plant)
            self._market.sort(key=_number)
            return
