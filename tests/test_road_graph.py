from core.road_graph import (attach_to_roads, load_facilities, load_graph, nearest_node,
                             route_line, to_roads)


def test_facilities():
    places = load_facilities()
    counts = places["kind"].value_counts()
    assert counts["puskesmas"] == 20
    assert counts["posyandu"] == 210  # the 378 without their own location are left out
    assert not places.loc[places["kind"] == "posyandu", "verified"].any()
    assert places["lat"].between(-5.8, -5.3).all() and places["lon"].between(119.4, 120).all()


def test_roads_nearest_node_and_line():
    graph = load_graph()
    roads, coords = to_roads(graph)
    assert set(roads) == set(coords)
    node, neighbours = next((n, r) for n, r in roads.items() if r)
    found, metres = nearest_node(graph, *coords[node])
    assert found == node and metres < 1
    line = route_line(graph, [node, neighbours[0][0]])
    assert line[0] == coords[node] and len(line) >= 2


def test_every_facility_gets_a_road():
    graph = load_graph()
    places = attach_to_roads(graph, load_facilities())
    assert places["node"].isin(graph.nodes).all()
