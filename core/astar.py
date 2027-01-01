"""Our own A* search, plus UCS, Greedy and BFS to compare it with.

Roads are a dictionary: {node: [(neighbour, length in metres), ...]}.
There can be many goals (all facilities); the search stops at the nearest one.
"""

import heapq
import math
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

EARTH_RADIUS_M = 6_371_009  # same value OSMnx uses for the road lengths

Roads = dict[int, list[tuple[int, float]]]
Coordinates = dict[int, tuple[float, float]]  # node -> (lat, lon)


@dataclass
class Route:
    path: list[int]
    distance_m: float
    nodes_expanded: int
    max_frontier: int


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Straight-line distance over the Earth's surface, in metres."""
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    a = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def make_heuristic(coords: Coordinates, goals: set[int]) -> Callable[[int], float]:
    """h(n) = straight line to the NEAREST goal.

    Admissible: a road is never shorter than the straight line, so h never
    overestimates. That is why A* is guaranteed to find the shortest route.
    """
    saved: dict[int, float] = {}

    def h(node: int) -> float:
        if node not in saved:
            saved[node] = min(haversine_m(*coords[node], *coords[g]) for g in goals)
        return saved[node]

    return h


def rebuild_path(came_from: dict[int, int], node: int) -> list[int]:
    """Walk backwards from the goal to the start, then reverse."""
    path = [node]
    while node in came_from:
        node = came_from[node]
        path.append(node)
    return path[::-1]


def _priority_search(roads: Roads, start: int, goals: set[int],
                     priority: Callable[[float, int], float]) -> Route | None:
    """Shared loop. Only `priority(g, node)` differs between A*, UCS and Greedy."""
    g_score = {start: 0.0}              # best known distance from the start
    came_from: dict[int, int] = {}      # previous node on that best route
    closed: set[int] = set()            # nodes we are finished with
    frontier = [(priority(0.0, start), start)]
    max_frontier = 1

    while frontier:
        _, node = heapq.heappop(frontier)   # the most promising node
        if node in closed:
            continue                        # an old, worse copy: skip it
        closed.add(node)
        if node in goals:
            return Route(rebuild_path(came_from, node), g_score[node], len(closed), max_frontier)
        for neighbour, length in roads.get(node, []):
            new_g = g_score[node] + length
            if neighbour not in closed and new_g < g_score.get(neighbour, math.inf):
                g_score[neighbour] = new_g
                came_from[neighbour] = node
                heapq.heappush(frontier, (priority(new_g, neighbour), neighbour))
        max_frontier = max(max_frontier, len(frontier))
    return None  # no route exists


def astar_route(roads: Roads, coords: Coordinates, start: int, goals: set[int]) -> Route | None:
    """A*: f(n) = g(n) + h(n)."""
    if not goals:
        return None
    h = make_heuristic(coords, goals)
    return _priority_search(roads, start, goals, lambda g, node: g + h(node))


def ucs_route(roads: Roads, start: int, goals: set[int]) -> Route | None:
    """Uniform-Cost Search: only g(n). Shortest route, but searches everywhere."""
    return _priority_search(roads, start, goals, lambda g, node: g)


def greedy_route(roads: Roads, coords: Coordinates, start: int, goals: set[int]) -> Route | None:
    """Greedy best-first: only h(n). Fast, but the route may be longer."""
    if not goals:
        return None
    h = make_heuristic(coords, goals)
    return _priority_search(roads, start, goals, lambda g, node: h(node))


def bfs_route(roads: Roads, start: int, goals: set[int]) -> Route | None:
    """Breadth-First Search: fewest road segments, which may be more metres."""
    distance = {start: 0.0}
    came_from: dict[int, int] = {}
    queue = deque([start])
    expanded, max_frontier = 0, 1
    while queue:
        node = queue.popleft()
        expanded += 1
        if node in goals:
            return Route(rebuild_path(came_from, node), distance[node], expanded, max_frontier)
        for neighbour, length in roads.get(node, []):
            if neighbour not in distance:
                distance[neighbour] = distance[node] + length
                came_from[neighbour] = node
                queue.append(neighbour)
        max_frontier = max(max_frontier, len(queue))
    return None
