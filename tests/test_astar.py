"""networkx is used here ONLY to check our own search."""

import random

import networkx as nx
import pytest

from core import astar
from core.road_graph import load_graph, to_roads


@pytest.fixture(scope="module")
def real_map():
    graph = load_graph()
    return graph, *to_roads(graph)


def test_haversine():
    # One degree of latitude is about 111.2 km.
    assert astar.haversine_m(0, 0, 1, 0) == pytest.approx(111_195, rel=0.001)


def test_small_map_picks_shorter_not_fewer_roads():
    roads = {1: [(3, 1000), (2, 300)], 2: [(3, 300)], 3: []}
    coords = {1: (0, 0), 2: (0, 0.001), 3: (0, 0.002)}
    best = astar.astar_route(roads, coords, 1, {3})
    assert (best.path, best.distance_m) == ([1, 2, 3], 600)
    assert astar.bfs_route(roads, 1, {3}).path == [1, 3]  # fewer roads, but longer


def test_start_is_goal_and_no_route():
    roads, coords = {1: [], 2: []}, {1: (0, 0), 2: (0, 1)}
    assert astar.astar_route(roads, coords, 1, {1}).distance_m == 0
    assert astar.astar_route(roads, coords, 1, {2}) is None
    assert astar.astar_route(roads, coords, 1, set()) is None
    assert astar.greedy_route(roads, coords, 1, set()) is None


def test_astar_is_optimal_on_the_real_map(real_map):
    graph, roads, coords = real_map
    rng = random.Random(7)
    nodes = sorted(coords)
    for _ in range(25):
        start, goals = rng.choice(nodes), set(rng.sample(nodes, 5))
        ours = astar.astar_route(roads, coords, start, goals)
        lengths = nx.single_source_dijkstra_path_length(graph, start, weight="length")
        assert ours.distance_m == pytest.approx(min(lengths[g] for g in goals))
        assert ours.path[0] == start and ours.path[-1] in goals
        steps = sum(dict(roads[a])[b] for a, b in zip(ours.path, ours.path[1:]))
        assert steps == pytest.approx(ours.distance_m)
        ucs = astar.ucs_route(roads, start, goals)
        assert ucs.distance_m == pytest.approx(ours.distance_m)
        assert ours.nodes_expanded <= ucs.nodes_expanded
        assert astar.greedy_route(roads, coords, start, goals).distance_m >= ours.distance_m - 0.01


def test_heuristic_never_overestimates(real_map):
    graph, _, coords = real_map
    goal = sorted(coords)[100]
    h = astar.make_heuristic(coords, {goal})
    real = nx.single_source_dijkstra_path_length(graph.reverse(), goal, weight="length")
    assert all(h(n) <= d + 0.01 for n, d in real.items())
