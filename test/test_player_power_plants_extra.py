"""Additional tests for PlayerPowerPlants.

Merge these into your existing TestPlayerPowerPlants class, or keep the file
as is. The two extra plants (oil_plant, eco_plant) are added to setUp below.

Where a test depends on a class that PlayerPowerPlants only delegates to, the
comment says which one:
    [Store]   StoreResources
    [Use]     UsePowerPlants
    [Max]     MaximumNumberOfUsablePowerPlants
    [PR/Pool] PlayerResources / ResourcePool

Note on remove_power_plant: its second argument is checked as the resources
the player KEEPS after the scrap (they must fit on the remaining plants).
"""
import unittest

from power_grid.player_power_plants import PlayerPowerPlants
from power_grid.player_resources import PlayerResources
from power_grid.resource_pool import ResourcePool
from power_grid.simple_types import (
    PowerPlant,
    PowerPlantNumber,
    RequestError,
    Resource,
)

COAL, OIL = Resource.COAL, Resource.OIL


class TestPlayerPowerPlantsExtra(unittest.TestCase):

    def setUp(self) -> None:
        self.player: PlayerPowerPlants = PlayerPowerPlants()

        # same plants as the existing suite
        self.coal_plant = PowerPlant(PowerPlantNumber(5), [COAL], 2, 3)
        self.hybrid_plant = PowerPlant(PowerPlantNumber(10), [COAL, OIL], 2, 4)
        # new: a dedicated oil plant and an ecological plant (needs nothing)
        self.oil_plant = PowerPlant(PowerPlantNumber(3), [OIL], 2, 1)
        self.eco_plant = PowerPlant(PowerPlantNumber(13), [], 0, 1)

    # ------------------------------------------------------------------
    # Plant limit (the auction relies on False meaning "over the limit")
    # ------------------------------------------------------------------
    def test_default_limit_three_plants_fourth_is_flagged_but_still_held(self) -> None:
        plants = [PowerPlant(PowerPlantNumber(n), [COAL], 1, 1) for n in (3, 4, 6, 7)]

        self.assertTrue(self.player.receive_power_plant(plants[0]))
        self.assertTrue(self.player.receive_power_plant(plants[1]))
        self.assertTrue(self.player.receive_power_plant(plants[2]))
        self.assertFalse(self.player.receive_power_plant(plants[3]))

        # the plant is added anyway: the player now has to scrap one
        self.assertEqual(len(self.player.power_plants), 4)

    def test_scrapping_back_to_the_limit_works(self) -> None:
        for n in (3, 4, 6, 7):
            self.player.receive_power_plant(PowerPlant(PowerPlantNumber(n), [COAL], 1, 1))

        self.assertIsNone(self.player.remove_power_plant(PowerPlantNumber(3), []))
        self.assertEqual(len(self.player.power_plants), 3)

    # ------------------------------------------------------------------
    # Scrapping a plant (remove_power_plant)
    # ------------------------------------------------------------------
    def test_scrap_with_kept_resources_that_fit(self) -> None:  # [Store]
        self.player.receive_power_plant(self.coal_plant)      # stores 4 coal
        self.player.receive_power_plant(self.hybrid_plant)    # stores 4 coal/oil

        result = self.player.remove_power_plant(PowerPlantNumber(10), [COAL] * 4)

        self.assertIsNone(result)
        self.assertEqual(self.player.power_plants, [self.coal_plant])

    def test_scrap_with_kept_resources_that_do_not_fit(self) -> None:  # [Store]
        self.player.receive_power_plant(self.coal_plant)
        self.player.receive_power_plant(self.hybrid_plant)

        result = self.player.remove_power_plant(PowerPlantNumber(10), [COAL] * 5)

        self.assertIsInstance(result, RequestError)
        self.assertEqual(self.player.power_plants, [self.coal_plant, self.hybrid_plant])

    def test_scrap_hybrid_kept_tokens_fit_on_dedicated_plants(self) -> None:  # [Store]
        for plant in (self.coal_plant, self.oil_plant, self.hybrid_plant):
            self.player.receive_power_plant(plant)

        # coal plant holds 4 coal, oil plant holds 4 oil
        result = self.player.remove_power_plant(PowerPlantNumber(10), [COAL] * 4 + [OIL] * 4)

        self.assertIsNone(result)
        self.assertEqual(self.player.power_plants, [self.coal_plant, self.oil_plant])

    def test_scrap_hybrid_kept_tokens_one_too_many(self) -> None:  # [Store]
        for plant in (self.coal_plant, self.oil_plant, self.hybrid_plant):
            self.player.receive_power_plant(plant)

        result = self.player.remove_power_plant(PowerPlantNumber(10), [COAL] * 4 + [OIL] * 5)

        self.assertIsInstance(result, RequestError)
        self.assertEqual(len(self.player.power_plants), 3)

    def test_scrap_a_plant_the_player_does_not_own(self) -> None:
        self.player.receive_power_plant(self.coal_plant)

        result = self.player.remove_power_plant(PowerPlantNumber(99), [])

        self.assertIsInstance(result, RequestError)
        self.assertEqual(self.player.power_plants, [self.coal_plant])

    def test_failed_scrap_can_be_retried(self) -> None:  # [Store]
        self.player.receive_power_plant(self.coal_plant)
        self.player.receive_power_plant(self.hybrid_plant)

        self.assertIsInstance(
            self.player.remove_power_plant(PowerPlantNumber(10), [COAL] * 5), RequestError
        )
        self.assertIsNone(self.player.remove_power_plant(PowerPlantNumber(10), [COAL] * 4))
        self.assertEqual(self.player.power_plants, [self.coal_plant])

    # ------------------------------------------------------------------
    # Hybrid storage: capacity is shared by both resource types (rulebook p. 3)
    # ------------------------------------------------------------------
    def test_hybrid_capacity_is_shared_between_the_two_types(self) -> None:  # [Store]
        self.player.receive_power_plant(self.hybrid_plant)    # 4 tokens in total

        self.assertTrue(self.player.can_store_resources([COAL] * 2 + [OIL] * 2))
        self.assertTrue(self.player.can_store_resources([COAL] * 4))
        self.assertFalse(self.player.can_store_resources([COAL] * 3 + [OIL] * 2))

    def test_dedicated_plants_take_their_own_resource_before_the_hybrid(self) -> None:  # [Store]
        self.player.receive_power_plant(self.coal_plant)      # 4 coal
        self.player.receive_power_plant(self.hybrid_plant)    # 4 coal/oil

        # 6 coal + 2 oil only fits if the coal plant takes 4 coal
        self.assertTrue(self.player.can_store_resources([COAL] * 6 + [OIL] * 2))
        self.assertFalse(self.player.can_store_resources([COAL] * 6 + [OIL] * 3))

    def test_scrap_leaving_the_hybrid_holds_at_most_four_tokens(self) -> None:  # [Store]
        self.player.receive_power_plant(self.coal_plant)
        self.player.receive_power_plant(self.hybrid_plant)

        too_many = self.player.remove_power_plant(PowerPlantNumber(5), [COAL] * 3 + [OIL] * 2)
        self.assertIsInstance(too_many, RequestError)
        self.assertEqual(len(self.player.power_plants), 2)

        self.assertIsNone(self.player.remove_power_plant(PowerPlantNumber(5), [COAL] * 2 + [OIL] * 2))
        self.assertEqual(self.player.power_plants, [self.hybrid_plant])

    # ------------------------------------------------------------------
    # use_power_plant
    # ------------------------------------------------------------------
    def test_use_duplicate_plant_number(self) -> None:
        self.player.receive_power_plant(self.coal_plant)

        result = self.player.use_power_plant(
            [PowerPlantNumber(5), PowerPlantNumber(5)], [COAL] * 4
        )

        self.assertIsInstance(result, RequestError)

    def test_use_too_many_tokens(self) -> None:
        self.player.receive_power_plant(self.coal_plant)

        result = self.player.use_power_plant([PowerPlantNumber(5)], [COAL] * 3)

        self.assertIsInstance(result, RequestError)

    def test_use_wrong_resource_type(self) -> None:  # [Use]
        self.player.receive_power_plant(self.coal_plant)

        result = self.player.use_power_plant([PowerPlantNumber(5)], [OIL] * 2)

        self.assertIsInstance(result, RequestError)

    def test_use_hybrid_with_oil_only(self) -> None:  # [Use]
        self.player.receive_power_plant(self.hybrid_plant)

        self.assertEqual(self.player.use_power_plant([PowerPlantNumber(10)], [OIL] * 2), 4)

    def test_use_hybrid_with_mixed_tokens(self) -> None:  # [Use]
        self.player.receive_power_plant(self.hybrid_plant)

        self.assertEqual(self.player.use_power_plant([PowerPlantNumber(10)], [COAL, OIL]), 4)

    def test_use_ecological_plant_needs_no_tokens(self) -> None:  # [Use]
        self.player.receive_power_plant(self.eco_plant)

        self.assertEqual(self.player.use_power_plant([PowerPlantNumber(13)], []), 1)

    def test_use_two_plants_together(self) -> None:  # [Use]
        self.player.receive_power_plant(self.coal_plant)
        self.player.receive_power_plant(self.oil_plant)

        result = self.player.use_power_plant(
            [PowerPlantNumber(5), PowerPlantNumber(3)], [COAL, COAL, OIL, OIL]
        )

        self.assertEqual(result, 3 + 1)

    def test_use_only_some_of_the_plants(self) -> None:  # [Use]
        self.player.receive_power_plant(self.coal_plant)
        self.player.receive_power_plant(self.hybrid_plant)

        # the coal plant stays idle: only the hybrid burns tokens
        self.assertEqual(self.player.use_power_plant([PowerPlantNumber(10)], [COAL] * 2), 4)

    # ------------------------------------------------------------------
    # number_of_connectable_cities
    # ------------------------------------------------------------------
    def test_connectable_cities_enough_tokens_for_every_plant(self) -> None:  # [Max]
        self.player.receive_power_plant(self.coal_plant)
        self.player.receive_power_plant(self.hybrid_plant)

        self.assertEqual(self.player.number_of_connectable_cities([COAL] * 4), 3 + 4)

    def test_connectable_cities_without_tokens(self) -> None:  # [Max]
        self.player.receive_power_plant(self.coal_plant)
        self.player.receive_power_plant(self.hybrid_plant)

        self.assertEqual(self.player.number_of_connectable_cities([]), 0)

    def test_connectable_cities_one_token_runs_nothing(self) -> None:  # [Max]
        self.player.receive_power_plant(self.coal_plant)
        self.player.receive_power_plant(self.hybrid_plant)

        self.assertEqual(self.player.number_of_connectable_cities([COAL]), 0)

    def test_connectable_cities_oil_only_runs_the_hybrid(self) -> None:  # [Max]
        self.player.receive_power_plant(self.coal_plant)
        self.player.receive_power_plant(self.hybrid_plant)

        self.assertEqual(self.player.number_of_connectable_cities([OIL] * 2), 4)

    def test_connectable_cities_ecological_plant_needs_nothing(self) -> None:  # [Max]
        self.player.receive_power_plant(self.eco_plant)
        self.player.receive_power_plant(self.coal_plant)

        self.assertEqual(self.player.number_of_connectable_cities([]), 1)

    def test_connectable_cities_no_plants(self) -> None:  # [Max]
        self.assertEqual(self.player.number_of_connectable_cities([COAL] * 4), 0)

    # ------------------------------------------------------------------
    # With PlayerResources and the pool
    # ------------------------------------------------------------------
    def _board_with_four_coal(self) -> tuple[ResourcePool, PlayerResources]:  # [PR/Pool]
        self.player.receive_power_plant(self.coal_plant)
        pool = ResourcePool()
        resources = PlayerResources(self.player, pool)
        self.assertIsNone(resources.buy_resources([COAL] * 4))
        return pool, resources

    def test_burned_resources_go_back_to_the_pool(self) -> None:  # [PR/Pool]
        # Rulebook p. 6: used tokens go to the supply, not onto the market.
        pool, resources = self._board_with_four_coal()
        in_a_fresh_pool = len(ResourcePool().take_resources([COAL] * 100))

        resources.use_power_plant([PowerPlantNumber(5)], [COAL] * 2)

        self.assertEqual(len(pool.take_resources([COAL] * 100)), in_a_fresh_pool + 2)

    def test_failed_use_consumes_nothing(self) -> None:  # [PR/Pool]
        pool, resources = self._board_with_four_coal()

        result = resources.use_power_plant([PowerPlantNumber(5)], [OIL] * 2)

        self.assertIsInstance(result, RequestError)
        self.assertEqual(resources.number_of_connectable_cities(), 3)
        self.assertEqual(resources.use_power_plant([PowerPlantNumber(5)], [COAL] * 2), 3)

    def test_cannot_burn_tokens_the_player_does_not_hold(self) -> None:  # [PR/Pool]
        self.player.receive_power_plant(self.coal_plant)
        resources = PlayerResources(self.player, ResourcePool())
        self.assertIsNone(resources.buy_resources([COAL]))

        result = resources.use_power_plant([PowerPlantNumber(5)], [COAL] * 2)

        self.assertIsInstance(result, RequestError)


if __name__ == "__main__":
    unittest.main()