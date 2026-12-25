"""Download the Jeneponto road map ONCE and save it to data/jeneponto_drive.graphml.

Run by hand:  python scripts/build_graph.py
The app only reads the saved file, so it never needs OpenStreetMap while running.
"""

from pathlib import Path

import osmnx as ox

ROOT = Path(__file__).resolve().parent.parent
GRAPH_PATH = ROOT / "data" / "jeneponto_drive.graphml"
PLACE = "Kabupaten Jeneponto, Sulawesi Selatan, Indonesia"


def main() -> None:
    # "drive" = roads for vehicles. Each edge gets a "length" in metres, our A* cost.
    graph = ox.graph_from_place(PLACE, network_type="drive")

    # Keep the largest part in which every intersection can reach every other one.
    # Otherwise a home could sit on a tiny cut-off road and have no route at all.
    before = len(graph)
    graph = ox.truncate.largest_component(graph, strongly=True)

    ox.save_graphml(graph, GRAPH_PATH)
    print(f"Nodes: {before} downloaded, {len(graph)} kept. Edges: {graph.number_of_edges()}")
    print(f"Saved to {GRAPH_PATH}")


if __name__ == "__main__":
    main()
