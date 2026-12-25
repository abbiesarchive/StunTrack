"""Small helpers shared by the Streamlit pages: cached loading and Indonesian texts."""

from pathlib import Path

import streamlit as st

from core import kmeans, knn_model, road_graph
from core.zscore import load_who_table

MODELS = Path(__file__).resolve().parent / "models"

STATUS_TEXT = {"severely_stunted": "Sangat pendek (stunting berat)",
               "stunted": "Pendek (stunting)", "normal": "Normal"}
RISK_TEXT = {"low": "Rendah", "medium": "Sedang", "high": "Tinggi"}
PRIORITY_TEXT = {"urgent": "Mendesak", "watch": "Pemantauan", "routine": "Rutin"}
# factor -> (question, short name)
FACTOR_TEXT = {
    "LowBirthWeight": ("Berat lahir anak kurang dari 2.500 gram?", "Berat lahir rendah"),
    "ShortMother": ("Tinggi ibu kurang dari 150 cm?", "Ibu bertubuh pendek"),
    "NoExclusiveBreastfeeding": ("Anak TIDAK mendapat ASI eksklusif 6 bulan?",
                                 "Tidak ASI eksklusif"),
    "UntreatedWater": ("Air minum TIDAK direbus atau diolah dulu?", "Air minum tidak diolah"),
    "UnimprovedLatrine": ("Keluarga TIDAK memiliki jamban yang layak?", "Jamban tidak layak"),
    "LowIncome": ("Keluarga termasuk kelompok ekonomi terbawah?", "Ekonomi terbawah"),
}
ADVICE_TEXT = {
    "refer_urgently": "Segera bawa anak ke puskesmas. Jangan menunggu jadwal posyandu berikutnya.",
    "refer_to_puskesmas": "Periksakan anak ke puskesmas untuk pemeriksaan dan penanganan gizi.",
    "nutrition_counselling": "Minta konseling gizi kepada bidan atau petugas gizi.",
    "home_visit": "Kader disarankan melakukan kunjungan rumah.",
    "remeasure_1_month": "Ukur ulang tinggi dan berat badan dalam 1 bulan.",
    "routine_posyandu": "Tetap datang ke posyandu setiap bulan.",
}
DISCLAIMER = ("StunTrack adalah alat bantu skrining, **bukan diagnosis**. "
              "Hasilnya perlu dipastikan oleh tenaga kesehatan.")


@st.cache_resource
def load_knn() -> knn_model.KNNClassifier:
    return knn_model.load_model(MODELS / "knn.joblib")


@st.cache_resource
def load_kmeans() -> kmeans.KMeans:
    return kmeans.load_model(MODELS / "kmeans.joblib")


@st.cache_data
def who_table(sex: str):
    return load_who_table(sex)


@st.cache_resource(show_spinner="Memuat peta jalan Jeneponto...")
def load_map():
    """The road graph, our road dictionaries, and facilities joined to the roads."""
    graph = road_graph.load_graph()
    roads, coords = road_graph.to_roads(graph)
    places = road_graph.attach_to_roads(graph, road_graph.load_facilities())
    return graph, roads, coords, places
