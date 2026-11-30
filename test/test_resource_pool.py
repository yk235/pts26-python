import json
import unittest
from power_grid.simple_types import Resource
from power_grid.resource_pool import ResourcePool

class TestResourcePool(unittest.TestCase):
    def setUp(self) -> None:
        self.pool: ResourcePool = ResourcePool(storage_resource=Resource.COAL, storage_count=8)

    def test_can_take_resources(self) -> None:
        self.assertEqual(self.pool.can_take_resources_from_storage_space([Resource.COAL]), True)
        self.assertEqual(self.pool.can_take_resources_from_storage_space([Resource.OIL]), False)
        self.assertEqual(self.pool.can_take_resources_from_storage_space([Resource.COAL, Resource.OIL]), False)
        self.assertEqual(self.pool.can_take_resources_from_storage_space([Resource.COAL, Resource.COAL, Resource.COAL]), True)
        self.assertEqual(self.pool.can_take_resources_from_storage_space([Resource.COAL]*8), True)
        self.assertEqual(self.pool.can_take_resources_from_storage_space([Resource.COAL]*9), False)

    def test_get_from_storage_space(self) -> None:
        with self.assertRaises(AssertionError):
            self.pool.get_from_storage_space([Resource.COAL, Resource.OIL])
            self.pool.get_from_storage_space([Resource.COAL]*9)
        self.pool.get_from_storage_space([Resource.COAL]*4)
        self.assertEqual(self.pool._storage_count, 4)

    def test_take_resources(self) -> None:
        self.assertCountEqual(self.pool.take_resources([Resource.COAL, Resource.OIL, Resource.GARBAGE]*12),
                              [Resource.COAL, Resource.OIL, Resource.GARBAGE]*12)
        self.assertEqual(self.pool._pool, {
            Resource.COAL: 12,
            Resource.OIL: 12,
            Resource.GARBAGE: 12,
            Resource.URANIUM: 12
        })
        self.assertCountEqual(self.pool.take_resources([Resource.COAL, Resource.OIL, Resource.GARBAGE, Resource.URANIUM]*13),
                              [Resource.COAL, Resource.OIL, Resource.GARBAGE, Resource.URANIUM]*12)
        self.assertEqual(self.pool._pool, {
            Resource.COAL: 0,
            Resource.OIL: 0,
            Resource.GARBAGE: 0,
            Resource.URANIUM: 0
        })

    def test_put_resources(self) -> None:
        self.pool.put_resources([Resource.COAL, Resource.OIL, Resource.GARBAGE, Resource.URANIUM, Resource.COAL])
        self.assertEqual(self.pool._pool, {
            Resource.COAL: 26,
            Resource.OIL: 25,
            Resource.GARBAGE: 25,
            Resource.URANIUM: 13
        })

    def test_to_string(self) -> None:
        self.pool.take_resources([Resource.COAL, Resource.OIL])
        self.pool.get_from_storage_space([Resource.COAL])
        self.assertEqual(self.pool.to_string(), json.dumps({
            "coal": 23,
            "oil": 23,
            "garbage": 24,
            "uranium": 12,
            "storage_space": {
                "coal": 7
            }
        }))

if __name__ == "__main__":
    unittest.main()