"""Finder page: shortest road route to the nearest facility, using our own A*."""

import folium
import streamlit as st
from folium.plugins import LocateControl
from streamlit_folium import st_folium

from core.astar import astar_route
from core.road_graph import nearest_node, route_line
from ui import load_map

CENTRE = (-5.62, 119.73)  # middle of Kabupaten Jeneponto

st.set_page_config(page_title="Cari posyandu | StunTrack", page_icon="🗺️")
st.title("Cari posyandu atau puskesmas")
st.write("Klik lokasi rumah di peta. Tombol lokasi di kiri atas peta membantu menemukan "
         "posisi Anda; setelah itu, klik titiknya.")

graph, roads, coords, places = load_map()
kind = st.radio("Tujuan", ["puskesmas", "posyandu"], horizontal=True,
                format_func={"puskesmas": "Puskesmas", "posyandu": "Posyandu"}.get)
if kind == "posyandu":
    st.warning("Lokasi posyandu masih perkiraan dari nama dusun atau desa, dan baru 210 dari "
               "588 posyandu yang punya lokasi. Tanyakan lokasi pastinya kepada kader.")
places = places[places["kind"] == kind]

home = st.session_state.get("home")
view = folium.Map(home or CENTRE, zoom_start=13 if home else 11)
LocateControl(auto_start=False).add_to(view)
for place in places.itertuples():
    folium.CircleMarker((place.lat, place.lon), radius=5, color="#1f6f8b", fill=True,
                        tooltip=place.name).add_to(view)

message = None
if home:
    folium.Marker(home, tooltip="Rumah", icon=folium.Icon(color="red", icon="home")).add_to(view)
    start, metres_to_road = nearest_node(graph, *home)
    if metres_to_road > 5000:
        message = ("error", "Titik ini terlalu jauh dari jalan di Kabupaten Jeneponto.")
    else:
        route = astar_route(roads, coords, start, set(places["node"].astype(int)))
        if route is None:
            message = ("error", "Tidak ada rute jalan dari titik ini.")
        else:
            # Two facilities can share an intersection: show the closest to the road.
            goal = (places[places["node"] == route.path[-1]].sort_values("metres_to_road").iloc[0])
            line = [home, *route_line(graph, route.path), (goal["lat"], goal["lon"])]
            folium.PolyLine(line, color="#d1495b", weight=5).add_to(view)
            folium.Marker((goal["lat"], goal["lon"]), tooltip=goal["name"],
                          icon=folium.Icon(color="green", icon="plus")).add_to(view)
            view.fit_bounds([[min(p[0] for p in line), min(p[1] for p in line)],
                             [max(p[0] for p in line), max(p[1] for p in line)]])
            total = route.distance_m + metres_to_road + goal["metres_to_road"]
            message = ("success", f"**{goal['name']}**, Kecamatan {goal['kecamatan'].title()}: "
                                  f"sekitar {total / 1000:.1f} km lewat jalan.")
            if not goal["verified"]:
                message = ("warning", message[1] + " Lokasinya masih perkiraan.")
            st.session_state["route_details"] = (
                f"A* memeriksa {route.nodes_expanded} dari {len(coords)} persimpangan.")

if message:
    getattr(st, message[0])(message[1])

clicked = st_folium(view, height=480, width=None, returned_objects=["last_clicked"], key="map")
point = (clicked or {}).get("last_clicked")
if point and (point["lat"], point["lng"]) != home:
    st.session_state["home"] = (point["lat"], point["lng"])
    st.rerun()

if home and message and message[0] != "error":
    st.caption(st.session_state["route_details"])
