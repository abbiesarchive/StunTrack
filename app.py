"""StunTrack home page. Run with: streamlit run app.py"""

import streamlit as st

from ui import DISCLAIMER

st.set_page_config(page_title="StunTrack", page_icon="📏")

st.title("StunTrack")
st.write("Skrining awal risiko stunting untuk balita 0–59 bulan di Kabupaten Jeneponto, "
         "dan rute ke posyandu atau puskesmas terdekat.")

st.page_link("pages/1_Skrining_Anak.py", label="Skrining anak", icon="📏")
st.page_link("pages/2_Cari_Posyandu.py", label="Cari posyandu atau puskesmas", icon="🗺️")
st.page_link("pages/3_Prioritas_Kader.py", label="Daftar prioritas untuk kader", icon="📋")

st.info(DISCLAIMER)

with st.expander("Bagaimana StunTrack bekerja?"):
    st.markdown("""
- **Aturan logika (WHO):** menentukan status dari tinggi badan menurut umur.
- **Bayesian network:** memperkirakan risiko dari kondisi keluarga dan penyebabnya.
- **KNN:** pendapat kedua dari umur, jenis kelamin, dan berat badan.
- **K-means:** mengelompokkan prioritas untuk kader.
- **A\\* search:** mencari rute jalan terpendek.
""")
