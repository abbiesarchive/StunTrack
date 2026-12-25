"""Priority list for cadres: who should be visited first?

The list lives only in this browser session. The site is public, so children's data
is never stored on the server; the cadre downloads a CSV instead.
"""

import pandas as pd
import streamlit as st

from ui import PRIORITY_TEXT, STATUS_TEXT

st.set_page_config(page_title="Prioritas kader | StunTrack", page_icon="📋")
st.title("Daftar prioritas kader")

children = st.session_state.get("children", [])
if not children:
    st.write("Belum ada anak di daftar. Lakukan skrining, lalu pilih "
             "“Tambahkan ke daftar prioritas”.")
    st.page_link("pages/1_Skrining_Anak.py", label="Skrining anak", icon="📏")
    st.stop()

order = {"urgent": 0, "watch": 1, "routine": 2}
# Within one group: lowest HAZ first, then highest risk.
ranked = sorted(children, key=lambda c: (order[c["priority"]], c["haz"], -c["risk"]))
table = pd.DataFrame([{
    "Prioritas": PRIORITY_TEXT[c["priority"]], "Nama": c["name"], "Umur (bulan)": c["age_months"],
    "Status": STATUS_TEXT[c["status"]], "HAZ": round(c["haz"], 2),
    "Risiko": f"{c['risk']:.0%}", "Saran": " ".join(c["advice"])} for c in ranked])

st.dataframe(table, hide_index=True)
st.download_button("Unduh CSV", table.to_csv(index=False).encode("utf-8-sig"),
                   "prioritas_stuntrack.csv", "text/csv")
st.caption("Daftar ini hilang saat halaman ditutup. Unduh CSV untuk menyimpannya, dan jaga "
           "kerahasiaan data anak.")
if st.button("Kosongkan daftar"):
    st.session_state["children"] = []
    st.rerun()
