from collections.abc import Iterable, Sequence
import heapq

from power_grid.interfaces import InterfaceConnections


class Connections(InterfaceConnections):
    # assuming every pair is included
    # 2**63 - unreachable value
    _distances: list[tuple[str, str, int]] # TODO: consider default value
    _neighbor_lists: dict[str, list[tuple[str, int]]] = dict()
    _cities_list: set[str] = set()
    UNAFFORDABLE: int  = 2 ** 63

    def __init__(self, distances: Sequence[tuple[str, str, int]]):
        self._distances = list(distances)
        self._neighbor_lists = dict()
        self._cities_list = set()
        distance: tuple[str, str, int]
        for distance in self._distances:
            if self._neighbor_lists.get(distance[0]) is None:
                self._neighbor_lists[distance[0]] = [(distance[1], distance[2])]
            else:
                self._neighbor_lists[distance[0]].append((distance[1], distance[2]))

            if self._neighbor_lists.get(distance[1]) is None:
                self._neighbor_lists[distance[1]] = [(distance[0], distance[2])]
            else:
                self._neighbor_lists[distance[1]].append((distance[0], distance[2]))

            self._cities_list.add(distance[0])
            self._cities_list.add(distance[1])

    def _calculate_connecting_cost_dijkstra(self, from_city: Iterable[str]) -> dict[str, int]:
        # attempt at multi_source_dijkstra implementation
        pq: list[tuple[int, str]] = []
        dist: dict[str, int] = {city: self.UNAFFORDABLE for city in self._neighbor_lists.keys()}

        for c in from_city:
            dist[c] = 0
            heapq.heappush(pq, (0, c))

        while pq:
            d: int
            u: str
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            to_process: tuple[str, int]
            for to_process in self._neighbor_lists[u]:
                new_dist: int = d+to_process[1]
                if new_dist < dist[to_process[0]]:
                    dist[to_process[0]] = new_dist
                    heapq.heappush(pq, (new_dist, to_process[0]))
        return dist


    def calculate_connecting_cost(self, from_cities: Sequence[str], to_cities: Sequence[str]) -> int:
        if not all(city in self._cities_list for city in from_cities):
            return self.UNAFFORDABLE
        if not all(city in self._cities_list for city in to_cities):
            return self.UNAFFORDABLE
        total_cost: int = 0

        from_cities_copy: set[str] = set(from_cities)
        to_cities_copy: set[str] = set(to_cities)
        # player doesn't have a network yet
        if not from_cities_copy:
            if not to_cities_copy:
                return 0
            else:
                from_cities_copy.add(to_cities_copy.pop())

        while to_cities_copy:
            calculation: dict[str, int] = self._calculate_connecting_cost_dijkstra(from_cities_copy)
            try:
                closest_city_name: str = min(filter(lambda x: x in to_cities_copy, calculation),
                                             key=lambda x: calculation[x])
            except ValueError:
                return self.UNAFFORDABLE
            if calculation[closest_city_name] == self.UNAFFORDABLE:
                return self.UNAFFORDABLE
            total_cost+=calculation[closest_city_name]

            to_cities_copy.remove(closest_city_name)
            from_cities_copy.add(closest_city_name)

        return total_cost