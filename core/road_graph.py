"""Load the saved road map and the health facilities (never downloads anything)."""

from pathlib import Path

import networkx as nx
import osmnx as ox
import pandas as pd

from core.astar import Coordinates, Roads

ROOT = Path(__file__).resolve().parent.parent
GRAPH_PATH = ROOT / "data" / "jeneponto_drive.graphml"
PROCESSED = ROOT / "data" / "processed"


def load_graph(path: Path = GRAPH_PATH) -> nx.MultiDiGraph:
    return ox.load_graphml(path)


def to_roads(graph: nx.MultiDiGraph) -> tuple[Roads, Coordinates]:
    """Turn the OSMnx graph into the simple dictionaries our A* uses."""
    coords = {n: (data["y"], data["x"]) for n, data in graph.nodes(data=True)}
    roads: Roads = {}
    for node in graph.nodes:
        # Two intersections can be joined by several roads: keep the shortest.
        roads[node] = [(neighbour, min(edge["length"] for edge in edges.values()))
                       for neighbour, edges in graph[node].items()]
    return roads, coords


def load_facilities() -> pd.DataFrame:
    """All puskesmas, plus posyandu that have a location of their own.

    Posyandu marked 'approx_puskesmas' are left out: their coordinates are just a
    copy of the puskesmas, so a route would lead to the wrong place.
    """
    puskesmas = pd.read_csv(PROCESSED / "puskesmas_coords.csv")
    puskesmas = puskesmas.assign(name="Puskesmas " + puskesmas["puskesmas"].str.title(),
                                 kind="puskesmas",
                                 verified=puskesmas["source"] != "approx_desa")
    posyandu = pd.read_csv(PROCESSED / "posyandu_coords.csv")
    posyandu = posyandu[posyandu["source"] != "approx_puskesmas"]
    # Nobody has confirmed these name matches yet, so none count as verified.
    posyandu = posyandu.assign(name="Posyandu " + posyandu["posyandu"].str.title(),
                               kind="posyandu", verified=False)
    columns = ["name", "kind", "kecamatan", "puskesmas", "lat", "lon", "verified"]
    both = pd.concat([puskesmas[columns], posyandu[columns]], ignore_index=True)
    both["kecamatan"] = both["kecamatan"].replace("TAMATALATEA", "TAMALATEA")
    return both


def attach_to_roads(graph: nx.MultiDiGraph, facilities: pd.DataFrame) -> pd.DataFrame:
    """Add the nearest intersection to every facility."""
    nodes, metres = ox.distance.nearest_nodes(
        graph, X=facilities["lon"].to_numpy(), Y=facilities["lat"].to_numpy(), return_dist=True)
    return facilities.assign(node=nodes, metres_to_road=metres)


def nearest_node(graph: nx.MultiDiGraph, lat: float, lon: float) -> tuple[int, float]:
    """Nearest intersection to a point, and how far away it is in metres."""
    node, metres = ox.distance.nearest_nodes(graph, X=lon, Y=lat, return_dist=True)
    return int(node), float(metres)


def route_line(graph: nx.MultiDiGraph, path: list[int]) -> list[tuple[float, float]]:
    """(lat, lon) points of the route, following the bends in each road."""
    first = graph.nodes[path[0]]
    line = [(first["y"], first["x"])]
    for a, b in zip(path, path[1:]):
        edge = min(graph[a][b].values(), key=lambda e: e["length"])
        if "geometry" in edge:
            line += [(lat, lon) for lon, lat in edge["geometry"].coords][1:]
        else:
            line.append((graph.nodes[b]["y"], graph.nodes[b]["x"]))
    return line
