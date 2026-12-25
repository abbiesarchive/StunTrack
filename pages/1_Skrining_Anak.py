"""Screening page: the parent or cadre fills in a form about one child."""

from datetime import date, timedelta

import streamlit as st

from core import bayes_net, rules
from core.kmeans import priority_group
from core.knn_model import SEX_CODES
from core.zscore import calculate_haz
from ui import (ADVICE_TEXT, DISCLAIMER, FACTOR_TEXT, PRIORITY_TEXT, RISK_TEXT, STATUS_TEXT,
                load_kmeans, load_knn, who_table)

st.set_page_config(page_title="Skrining anak | StunTrack", page_icon="📏")
st.title("Skrining anak")

today = date.today()
with st.form("screening"):
    name = st.text_input("Nama panggilan atau inisial (boleh kosong)", max_chars=30)
    sex = st.radio("Jenis kelamin", ["F", "M"], horizontal=True,
                   format_func={"F": "Perempuan", "M": "Laki-laki"}.get)
    birth_date = st.date_input("Tanggal lahir", value=None, format="DD/MM/YYYY",
                               min_value=today - timedelta(days=1856), max_value=today)
    left, right = st.columns(2)
    height = left.number_input("Tinggi atau panjang badan (cm)", 40.0, 130.0, None, 0.1)
    weight = right.number_input("Berat badan (kg)", 1.0, 40.0, None, 0.1)
    position = st.radio("Cara mengukur", ["lying", "standing"], horizontal=True,
                        format_func={"lying": "Berbaring", "standing": "Berdiri"}.get,
                        help="Panjang saat berbaring sekitar 0,7 cm lebih besar daripada berdiri.")
    st.subheader("Kondisi keluarga")
    st.caption("Pilih “Tidak tahu” jika ragu. Sistem tetap dapat menghitung risikonya.")
    choices = {factor: st.radio(question, ["Ya", "Tidak", "Tidak tahu"], index=2,
                                horizontal=True, key=factor)
               for factor, (question, _) in FACTOR_TEXT.items()}
    submitted = st.form_submit_button("Lihat hasil", type="primary")

if submitted:
    if birth_date is None or height is None or weight is None:
        st.error("Isi tanggal lahir, tinggi badan, dan berat badan terlebih dahulu.")
        st.stop()

    age_days = (today - birth_date).days
    # Whole months lived, the same way the dataset counts age.
    age_months = int(age_days / 30.4375)
    # "Tidak tahu" is left out, so the network adds up both possibilities.
    answers = {f: c == "Ya" for f, c in choices.items() if c != "Tidak tahu"}

    haz = calculate_haz(height, sex, age_days, position, who_table(sex))
    if not -6 <= haz <= 6:
        st.error("Tinggi badan ini tidak wajar untuk umurnya. Periksa kembali tanggal lahir "
                 "dan hasil pengukuran.")
        st.stop()
    status = rules.classify_status(haz)
    risk = bayes_net.stunting_risk(answers)
    knn = load_knn()
    votes = int(knn.votes([[age_months, SEX_CODES[sex], weight]])[0])
    warning = votes >= knn.min_votes
    priority = priority_group(load_kmeans(), risk, haz)
    facts = rules.forward_chain(rules.build_facts(haz, risk, warning))

    st.session_state["result"] = {
        "name": name or "Tanpa nama", "age_months": age_months, "haz": haz, "status": status,
        "risk": risk, "votes": votes, "k": knn.k, "warning": warning, "priority": priority,
        "advice": [text for fact, text in ADVICE_TEXT.items() if fact in facts],
        "answers": answers}
    st.session_state["saved"] = False

result = st.session_state.get("result")
if result:
    st.divider()
    st.header(f"Hasil: {result['name']}, {result['age_months']} bulan")

    text = f"**Status menurut WHO: {STATUS_TEXT[result['status']]}** (HAZ {result['haz']:.2f})"
    {"severely_stunted": st.error, "stunted": st.warning, "normal": st.success}[
        result["status"]](text)
    if rules.is_borderline(result["haz"]):
        st.warning("Tinggi badan masih normal, tetapi sudah mendekati batas stunting (HAZ −2).")

    a, b = st.columns(2)
    a.metric("Risiko dari kondisi keluarga", f"{result['risk']:.0%}",
             help="Rata-rata nasional 19,8% (SSGI 2024). Angka ini tidak memakai tinggi badan.")
    a.write(f"Tingkat risiko: **{RISK_TEXT[rules.risk_level(result['risk'])]}**")
    b.metric("Kelompok prioritas", PRIORITY_TEXT[result["priority"]])

    st.subheader("Saran")
    for line in result["advice"]:
        st.markdown(f"- {line}")

    causes = [row for row in bayes_net.rank_causes(result["answers"])
              if result["answers"].get(row[0])]
    st.subheader("Faktor yang paling berpengaruh")
    if causes:
        for number, (factor, *_, times) in enumerate(causes, 1):
            # Latrine and water only count together (see docs/cpt_sources.md).
            effect = (f"peluang {times:.1f} kali lebih besar pada anak stunting" if times > 1.005
                      else "tidak menambah risiko sendirian dalam model ini")
            st.markdown(f"{number}. **{FACTOR_TEXT[factor][1]}**: {effect}")
    else:
        st.write("Tidak ada faktor risiko yang dijawab “Ya”.")

    st.subheader("Pendapat kedua dari data")
    st.write(f"{result['votes']} dari {result['k']} anak Jeneponto dengan umur, jenis kelamin, "
             "dan berat yang paling mirip mengalami stunting. "
             + ("**Sebaiknya pertumbuhan anak dipantau.**" if result["warning"]
                else "Tidak ada tanda tambahan."))

    st.info(DISCLAIMER)
    if st.button("Tambahkan ke daftar prioritas", disabled=st.session_state["saved"]):
        st.session_state.setdefault("children", []).append(result)
        st.session_state["saved"] = True
        st.rerun()
    if st.session_state["saved"]:
        st.success("Sudah ditambahkan ke daftar prioritas.")
    st.page_link("pages/2_Cari_Posyandu.py", label="Cari fasilitas terdekat", icon="🗺️")
