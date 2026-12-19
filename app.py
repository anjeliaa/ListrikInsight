"""ListrikInsight: perkiraan konsumsi listrik harian dan peringatan hari boros."""

import warnings
from pathlib import Path

import altair as alt
import joblib
import numpy as np
import pandas as pd
import streamlit as st

BASE = Path(__file__).parent
SARAN = {
    "Dapur": "Periksa penggunaan oven, microwave, dan peralatan dapur berdaya besar. Hindari menyalakan beberapa peralatan berdaya besar secara bersamaan.",
    "Laundry": "Periksa pola penggunaan kelompok laundry. Gunakan mesin cuci saat muatan cukup dan kurangi penggunaan pengering jika tersedia.",
    "Pemanas air & AC": "Periksa durasi pemanas air dan AC. Atur suhu seperlunya dan matikan perangkat ketika tidak digunakan.",
    "Lainnya": "Kelompok ini mencakup peralatan yang tidak terukur secara khusus. Periksa perangkat yang menyala lama atau berada dalam mode siaga.",
}
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
MIN_NAIK = 0.5  # kWh/hari: kenaikan kelompok di bawah ini dianggap tidak berarti (sama dengan notebook)

# Palet hijau
GELAP, HIJAU, HIJAU_MUDA, AMBER = "#0d2a1a", "#22a64a", "#bfe3c8", "#e39a2d"
WARNA_KELOMPOK = ["#0d2a1a", "#22a64a", "#7cc58f", "#c9e5d0"]
FONT = "Plus Jakarta Sans, Segoe UI, Helvetica, Arial, sans-serif"
HALAMAN = ["Prediksi", "Kelompok pemakaian", "Riwayat", "Tentang model"]

st.set_page_config(page_title="ListrikInsight", page_icon="⚡", layout="wide",
                   initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif; }
.stApp { background: #edf3ee; }
.block-container { max-width: 1280px; padding: 1.6rem 2rem 3rem; }
[data-testid="stToolbar"], [data-testid="stDeployButton"], [data-testid="stAppDeployButton"],
[data-testid="stDecoration"], footer { display: none !important; }
[data-testid="stHeader"] { background: transparent; }

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #0b2314 0%, #0d2a1a 100%); }
[data-testid="stSidebar"] label, [data-testid="stSidebar"] p, [data-testid="stSidebar"] span,
[data-testid="stSidebar"] small, [data-testid="stSidebar"] .stCaption { color: #d5e8da; }
[data-testid="stSidebar"] [data-testid="stSidebarHeader"] { padding-bottom: 0; }
.merek { display:flex; align-items:center; gap:.6rem; font-weight:800; font-size:1.25rem; color:#fff; margin:.2rem 0 1.2rem; }
.merek .logo { display:flex; gap:3px; }
.merek .logo i { display:block; width:5px; height:20px; border-radius:2px; background:#2fd25f; }
.merek .logo i:nth-child(2) { opacity:.7; height:16px; margin-top:4px; }
.merek .logo i:nth-child(3) { opacity:.4; height:12px; margin-top:8px; }
.sisi-judul { color:#7fa58b; font-size:.72rem; font-weight:700; letter-spacing:.1em; text-transform:uppercase; margin:1.1rem 0 .4rem; }
.st-key-nav [role="radiogroup"] { gap:.25rem; }
.st-key-nav label { width:100%; padding:.65rem .85rem; border-radius:12px; cursor:pointer; }
.st-key-nav label > div > div:first-child:not([data-testid]) { display:none; }
.st-key-nav label p { font-weight:600; font-size:.95rem; }
.st-key-nav label:hover { background: rgba(255,255,255,.06); }
.st-key-nav label[data-selected="true"] { background: rgba(47,210,95,.18); }
.st-key-nav label[data-selected="true"] p { color:#fff; }
[data-testid="stSidebar"] label:has(input[role="switch"]) > div:first-of-type { background:#3d6b4d !important; border-radius:999px; }
[data-testid="stSidebar"] label:has(input[role="switch"]:checked) > div:first-of-type { background:#22a64a !important; }
[data-testid="stSidebar"] [data-testid="stFileUploader"] section { background:#173a26; border:1px dashed #3d6b4d; }
[data-testid="stSidebar"] [data-testid="stFileUploader"] small { color:#9cc2a7; }
[data-testid="stSidebar"] [data-testid="stFileUploader"] button { color:#0d2a1a; }
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button p { color:#0d2a1a; }

/* ---------- Judul halaman ---------- */
.judul { font-size:2rem; font-weight:800; color:#0d2a1a; margin:0; line-height:1.15; }
.judul-sub { color:#5d7a66; font-size:.92rem; margin:.2rem 0 0; }

/* ---------- Kartu ---------- */
[class*="st-key-kartu"] {
  background:#fff; border-radius:20px; padding:1.25rem 1.4rem;
  box-shadow: 0 2px 14px rgba(13,42,26,.05);
}
.k-judul { font-size:1.05rem; font-weight:800; color:#0d2a1a; margin:0 0 .15rem; }
.k-sub { color:#5d7a66; font-size:.84rem; margin:0 0 .6rem; }
.k-label { color:#5d7a66; font-size:.82rem; font-weight:600; }
.k-angka { color:#0d2a1a; font-size:2.1rem; font-weight:800; line-height:1.15; margin:.25rem 0 .2rem; }
.k-angka small { font-size:1rem; font-weight:600; color:#5d7a66; }
.k-cat { color:#5d7a66; font-size:.8rem; line-height:1.45; margin-top:.4rem; }

.hero { background: linear-gradient(135deg, #0a2113 0%, #123a22 100%); color:#fff;
  border-radius: 20px 56px 20px 20px; padding:1.35rem 1.5rem; min-height:215px;
  box-shadow: 0 6px 22px rgba(13,42,26,.22); }
.hero .k-label { color:#9fd0ae; }
.hero .angka { font-size:3rem; font-weight:800; line-height:1.1; margin:.35rem 0 .5rem; }
.hero .angka small { font-size:1.1rem; font-weight:600; color:#9fd0ae; }
.hero .kisaran { color:#c4e3cd; font-size:.86rem; margin-top:.7rem; }
.chip { display:inline-block; padding:.28rem .7rem; border-radius:999px; font-size:.8rem; font-weight:700; }
.chip.ok { background:rgba(47,210,95,.18); color:#6ff09a; }
.chip.warn { background:rgba(227,154,45,.22); color:#ffc56b; }
.pucat { background:#d9e9db; border-radius:20px; padding:1.25rem 1.4rem; min-height:215px; }
.putih { background:#fff; border-radius:20px; padding:1.25rem 1.4rem; min-height:215px; box-shadow: 0 2px 14px rgba(13,42,26,.05); }

.saran { border-radius:16px; padding:1rem 1.1rem; background:#fff6e6; border:1px solid #f3dcae; color:#6b4309; line-height:1.5; }
.saran b { color:#4d2f05; font-size:1.05rem; }
.aman { border-radius:16px; padding:1rem 1.1rem; background:#e7f5ea; border:1px solid #c5e5cd; color:#155a2d; line-height:1.5; }
.aman b { color:#0d4021; }

div[data-testid="stDateInput"] label p { font-weight:600; color:#0d2a1a; }
div[data-testid="stTabs"] button { font-weight:700; }
[data-testid="stDataFrame"] { border-radius:14px; overflow:hidden; }
.kaki { text-align:center; color:#6c8a75; font-size:.78rem; margin-top:2rem; }
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------ data & model
@st.cache_resource
def muat_model():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return joblib.load(BASE / "model.joblib")


@st.cache_data
def muat_riwayat_contoh():
    return baca_riwayat(BASE / "riwayat_harian.csv")


def baca_riwayat(sumber):
    df = pd.read_csv(sumber)
    kolom_tanggal = next((c for c in df.columns if c.lower() in ("tanggal", "waktu")), df.columns[0])
    df[kolom_tanggal] = pd.to_datetime(df[kolom_tanggal], errors="coerce")
    df = df.set_index(kolom_tanggal)
    df.index = pd.to_datetime(df.index, errors="coerce")
    df = df.loc[~df.index.isna()].copy()
    df.index = df.index.normalize()
    df = df[~df.index.duplicated(keep="last")].sort_index()
    for c in df.columns:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df.asfreq("D")


def fitur_untuk(riwayat, hari_target, fitur):
    akhir = hari_target - pd.Timedelta(days=1)
    k = riwayat["kwh"].loc[:akhir]
    idx = pd.date_range(end=akhir, periods=7)
    k7 = k.reindex(idx)
    bulan = hari_target.month
    baris = {
        "lag1": k7.iloc[-1],
        "lag7": k7.iloc[0],
        "rata7": k7.mean() if k7.notna().sum() >= 4 else np.nan,
        "akhir_pekan": int(hari_target.dayofweek >= 5),
        "bulan_sin": np.sin(2 * np.pi * bulan / 12),
        "bulan_cos": np.cos(2 * np.pi * bulan / 12),
    }
    return pd.DataFrame([baris])[fitur]


def analisis_kelompok(riwayat, hari_target, kelompok, jendela, dasar):
    akhir = hari_target - pd.Timedelta(days=1)
    awal_recent = akhir - pd.Timedelta(days=jendela - 1)
    awal_base = akhir - pd.Timedelta(days=jendela + dasar - 1)
    akhir_base = akhir - pd.Timedelta(days=jendela)
    recent = riwayat.loc[awal_recent:akhir, kelompok]
    baseline = riwayat.loc[awal_base:akhir_base, kelompok]
    rows = []
    for nama in kelompok:
        a = recent[nama].dropna()
        b = baseline[nama].dropna()
        if len(a) < max(4, jendela // 2) or len(b) < max(10, dasar // 2):
            continue
        mean_a, mean_b = a.mean(), b.mean()
        rows.append({
            "Kelompok": nama,
            f"{jendela} hari terakhir": mean_a,
            f"{dasar} hari sebelumnya": mean_b,
            "Perubahan (kWh/hari)": mean_a - mean_b,
            "Perubahan (%)": ((mean_a - mean_b) / mean_b * 100) if mean_b else np.nan,
        })
    return pd.DataFrame(rows)


def kelompok_naik(tren):
    """Kelompok dengan kenaikan terbesar, hanya bila kenaikannya berarti (>= MIN_NAIK kWh/hari)."""
    if tren is None or tren.empty:
        return None
    baris = tren.sort_values("Perubahan (kWh/hari)", ascending=False).iloc[0]
    return baris if baris["Perubahan (kWh/hari)"] >= MIN_NAIK else None


def jelaskan_prediksi(paket, X):
    """Uraikan prediksi Ridge menjadi sumbangan tiap faktor terhadap 'hari rata-rata' data latih."""
    try:
        sc = paket["model"].named_steps["standardscaler"]
        rg = paket["model"].named_steps["ridge"]
    except (AttributeError, KeyError):
        return None
    f = list(paket["fitur"])
    x = X.iloc[0].to_numpy(dtype=float)
    sumbangan = dict(zip(f, rg.coef_ * (x - sc.mean_) / sc.scale_))
    nilai = dict(zip(f, x))
    rata = dict(zip(f, sc.mean_))
    baris = []
    for k, label in (("lag1", "Konsumsi kemarin"), ("lag7", "Konsumsi 7 hari lalu"),
                     ("rata7", "Rata-rata 7 hari terakhir")):
        if k in sumbangan:
            baris.append({"Faktor": label, "Sumbangan": sumbangan[k],
                          "Keterangan": f"{nilai[k]:.1f} kWh (rata-rata data latih {rata[k]:.1f} kWh)"})
    if "akhir_pekan" in sumbangan:
        baris.append({"Faktor": "Jenis hari", "Sumbangan": sumbangan["akhir_pekan"],
                      "Keterangan": "akhir pekan" if nilai["akhir_pekan"] else "hari kerja"})
    if "bulan_sin" in sumbangan and "bulan_cos" in sumbangan:
        baris.append({"Faktor": "Bulan (musim)", "Sumbangan": sumbangan["bulan_sin"] + sumbangan["bulan_cos"],
                      "Keterangan": "pola bulanan data latih"})
    return {"dasar": float(rg.intercept_), "tabel": pd.DataFrame(baris)}


# ------------------------------------------------------------------ pembantu tampilan
def fmt(x, nd=1):
    """Angka dengan koma desimal, atau 'tidak tercatat' bila tidak ada."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "tidak tercatat"
    return f"{x:.{nd}f}".replace(".", ",")


def format_tanggal(t):
    return f"{HARI[t.dayofweek]}, {t.day} {BULAN[t.month - 1]} {t.year}"


def judul_kartu(judul, sub=None):
    html = f"<div class='k-judul'>{judul}</div>"
    if sub:
        html += f"<div class='k-sub'>{sub}</div>"
    st.markdown(html, unsafe_allow_html=True)


def rapikan(chart):
    return (chart.configure(background="transparent", font=FONT).configure_view(stroke=None)
            .configure_axis(gridColor="#e6eee8", domainColor="#cfdcd2", tickColor="#cfdcd2",
                            labelColor="#5d7a66", titleColor="#5d7a66", labelFont=FONT, titleFont=FONT)
            .configure_legend(labelColor="#35523f", labelFont=FONT))


def grafik_tren(riwayat, target, prediksi, batas, rentang, hari=30):
    awal = target - pd.Timedelta(days=hari)
    hist = riwayat.loc[awal:target - pd.Timedelta(days=1), ["kwh"]].dropna().reset_index()
    hist.columns = ["Tanggal", "Konsumsi"]
    hist["Jenis"] = "Aktual"
    pred = pd.DataFrame({"Tanggal": [target], "Konsumsi": [prediksi], "Jenis": ["Perkiraan"]})
    gabung = pd.concat([hist, pred], ignore_index=True)
    warna_pred = AMBER if prediksi > batas else GELAP
    batang = alt.Chart(gabung).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3, size=11).encode(
        x=alt.X("Tanggal:T", title=None, axis=alt.Axis(format="%d %b", tickCount=7, labelAngle=0)),
        y=alt.Y("Konsumsi:Q", title="kWh per hari"),
        color=alt.Color("Jenis:N", scale=alt.Scale(domain=["Aktual", "Perkiraan"], range=[HIJAU_MUDA, warna_pred]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("Tanggal:T", title="Tanggal"), alt.Tooltip("Konsumsi:Q", format=".1f", title="kWh"),
                 alt.Tooltip("Jenis:N", title="Data")])
    garis = alt.Chart(pd.DataFrame({"Batas": [batas]})).mark_rule(
        color=GELAP, strokeDash=[5, 4], strokeWidth=1.5).encode(y="Batas:Q")
    lapis = batang + garis
    if rentang is not None:
        band = pd.DataFrame({"Tanggal": [target], "bawah": [rentang[0]], "atas": [rentang[1]]})
        lapis = lapis + alt.Chart(band).mark_rule(color=HIJAU, strokeWidth=3).encode(
            x="Tanggal:T", y="bawah:Q", y2="atas:Q")
    return rapikan(lapis.properties(height=300))


def grafik_pengaruh(tabel):
    t = tabel.copy()
    t["Arah"] = np.where(t["Sumbangan"] >= 0, "Menaikkan", "Menurunkan")
    c = alt.Chart(t).mark_bar(cornerRadiusEnd=5, size=22).encode(
        y=alt.Y("Faktor:N", sort=alt.SortField("Sumbangan", order="descending"), title=None,
                axis=alt.Axis(labelLimit=260, labelOverlap=False)),
        x=alt.X("Sumbangan:Q", title="Pengaruh terhadap perkiraan (kWh)"),
        color=alt.Color("Arah:N", scale=alt.Scale(domain=["Menaikkan", "Menurunkan"], range=[HIJAU, GELAP]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=["Faktor", alt.Tooltip("Sumbangan:Q", format="+.2f"), "Keterangan"])
    return rapikan(c.properties(height=250))


def grafik_kelompok(tabel, jendela, dasar):
    long = tabel.melt(id_vars="Kelompok",
                      value_vars=[f"{jendela} hari terakhir", f"{dasar} hari sebelumnya"],
                      var_name="Periode", value_name="Rata-rata kWh/hari")
    c = alt.Chart(long).mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5).encode(
        x=alt.X("Kelompok:N", title=None, axis=alt.Axis(labelAngle=0, labelLimit=220)),
        y=alt.Y("Rata-rata kWh/hari:Q", title="kWh per hari"),
        xOffset="Periode:N",
        color=alt.Color("Periode:N", scale=alt.Scale(domain=[f"{dasar} hari sebelumnya", f"{jendela} hari terakhir"],
                                                     range=[HIJAU_MUDA, GELAP]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=["Kelompok", "Periode", alt.Tooltip("Rata-rata kWh/hari:Q", format=".2f")])
    return rapikan(c.properties(height=300))


def kartu_stat(label, nilai, sub=""):
    st.markdown(f"<div class='putih' style='min-height:0'><div class='k-label'>{label}</div>"
                f"<div class='k-angka'>{nilai}</div><div class='k-cat'>{sub}</div></div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ halaman
def halaman_prediksi(riwayat, target, batas, paket, hasil):
    prediksi, rentang, penjelasan = hasil["prediksi"], hasil["rentang"], hasil["penjelasan"]
    naik, tren, aktual, kemarin = hasil["naik"], hasil["tren"], hasil["aktual"], hasil["kemarin"]
    jendela, dasar = paket["jendela"], paket["dasar"]
    boros = prediksi > batas

    c1, c2, c3 = st.columns([1.35, 1, 1])
    with c1:
        selisih = abs(prediksi - batas)
        chip = (f"<span class='chip warn'>▲ {fmt(selisih)} kWh di atas batas</span>" if boros
                else f"<span class='chip ok'>▼ {fmt(selisih)} kWh di bawah batas</span>")
        kisaran = (f"<div class='kisaran'>Kemungkinan antara <b>{fmt(rentang[0])}</b> dan <b>{fmt(rentang[1])}</b> kWh</div>"
                   if rentang else "")
        st.markdown(f"""<div class='hero'>
            <div class='k-label'>Perkiraan konsumsi · {format_tanggal(target)}</div>
            <div class='angka'>{fmt(prediksi)} <small>kWh</small></div>
            {chip}{kisaran}</div>""", unsafe_allow_html=True)
    with c2:
        catatan = ("Batas ada di dalam kisaran kemungkinan, jadi status ini belum pasti."
                   if rentang and rentang[0] <= batas <= rentang[1]
                   else "Bisa diubah di panel sebelah kiri.")
        st.markdown(f"""<div class='putih'>
            <div class='k-label'>Batas hari boros</div>
            <div class='k-angka'>{fmt(batas)} <small>kWh</small></div>
            <div class='k-cat'>{catatan}</div></div>""", unsafe_allow_html=True)
    with c3:
        if pd.notna(aktual):
            selisih_a = f"{aktual - prediksi:+.1f}".replace(".", ",")
            arah = "lebih rendah" if aktual < prediksi else "lebih tinggi"
            st.markdown(f"""<div class='pucat'>
                <div class='k-label'>Yang terjadi sebenarnya</div>
                <div class='k-angka'>{fmt(aktual)} <small>kWh</small></div>
                <div class='k-cat'>Pembanding dari data asli pada tanggal ini. Selisihnya {selisih_a} kWh
                ({arah} dari perkiraan).</div></div>""", unsafe_allow_html=True)
        else:
            nilai = f"{fmt(kemarin)} <small>kWh</small>" if pd.notna(kemarin) else "Tidak ada data"
            st.markdown(f"""<div class='pucat'>
                <div class='k-label'>Konsumsi kemarin</div>
                <div class='k-angka'>{nilai}</div>
                <div class='k-cat'>Tanggal ini belum terjadi, jadi belum ada angka sebenarnya untuk dibandingkan.</div>
                </div>""", unsafe_allow_html=True)

    st.write("")
    with st.container(key="kartu_tren"):
        judul_kartu("Konsumsi 30 hari terakhir dan perkiraan",
                    "Batang gelap atau oranye adalah perkiraan. Garis hijau tebal di atasnya adalah kisaran kemungkinan, "
                    "dan garis putus-putus adalah batas hari boros.")
        st.altair_chart(grafik_tren(riwayat, target, prediksi, batas, rentang), width="stretch")

    st.write("")
    kiri, kanan = st.columns([1.35, 1])
    with kiri, st.container(key="kartu_pengaruh"):
        judul_kartu("Apa yang memengaruhi perkiraan ini?")
        if penjelasan is None:
            st.info("Penjelasan per faktor hanya tersedia untuk model Ridge.")
        else:
            urut = penjelasan["tabel"].reindex(
                penjelasan["tabel"]["Sumbangan"].abs().sort_values(ascending=False).index)
            pendorong = "; ".join(
                f"{r.Faktor.lower()} ({r.Keterangan}) {'menaikkan' if r.Sumbangan > 0 else 'menurunkan'} "
                f"perkiraan sekitar {abs(r.Sumbangan):.1f} kWh".replace(".", ",")
                for r in urut.head(2).itertuples())
            st.markdown(f"<div class='k-sub'>Hari rata-rata pada data latih sekitar {fmt(penjelasan['dasar'])} kWh. "
                        f"Untuk tanggal ini, pengaruh terbesar: {pendorong}.</div>", unsafe_allow_html=True)
            st.altair_chart(grafik_pengaruh(penjelasan["tabel"]), width="stretch")
            st.caption("Konsumsi kemarin, 7 hari lalu, dan rata-rata 7 hari saling berkaitan, sehingga pembagian "
                       "pengaruhnya hanya perkiraan. Ini cara model menghitung, bukan sebab-akibat.")
    with kanan, st.container(key="kartu_saran"):
        if boros:
            judul_kartu("Peringatan hari boros", "Perkiraan melewati batas. Ini kelompok yang paling naik belakangan ini.")
            if naik is not None:
                st.markdown(
                    f"<div class='saran'><b>{naik['Kelompok']}</b><br>"
                    f"Rata-rata {jendela} hari terakhir naik {fmt(naik['Perubahan (kWh/hari)'], 2)} kWh/hari "
                    f"({naik['Perubahan (%)']:+.1f}%) dibanding {dasar} hari sebelumnya.<br><br>"
                    f"{SARAN[naik['Kelompok']]}</div>".replace("%)", "%)"), unsafe_allow_html=True)
                st.caption("Petunjuk ini berdasarkan tren, bukan bukti sebab-akibat, dan tidak menjamin penghematan.")
            elif tren is None or tren.empty:
                st.info("Data per kelompok belum cukup untuk menunjukkan kelompok yang naik.")
            else:
                st.info(f"Tidak ada kelompok yang naik berarti (minimal {fmt(MIN_NAIK)} kWh/hari) "
                        f"dibanding {dasar} hari sebelumnya, jadi tidak ada petunjuk kelompok.")
        else:
            judul_kartu("Tidak ada peringatan")
            st.markdown("<div class='aman'><b>Perkiraan masih di bawah batas.</b><br>"
                        "Saran penghematan hanya muncul pada hari yang diperkirakan boros.</div>",
                        unsafe_allow_html=True)


def halaman_kelompok(riwayat, target, kelompok, jendela, dasar, tren, naik):
    with st.container(key="kartu_kel"):
        judul_kartu("Kelompok mana yang naik?",
                    f"Rata-rata {jendela} hari terakhir dibandingkan {dasar} hari sebelumnya, sebelum tanggal terpilih.")
        if tren.empty:
            st.info("Data per kelompok belum cukup untuk membandingkan kedua periode.")
        else:
            if naik is not None:
                st.markdown(f"<div class='saran'><b>{naik['Kelompok']}</b> naik paling besar: "
                            f"{fmt(naik['Perubahan (kWh/hari)'], 2)} kWh/hari ({naik['Perubahan (%)']:+.1f}%). "
                            "Saran penghematan muncul di halaman Prediksi hanya bila perkiraan melewati batas.</div>",
                            unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='aman'>Tidak ada kelompok yang naik berarti (minimal {fmt(MIN_NAIK)} kWh/hari).</div>",
                            unsafe_allow_html=True)
            st.write("")
            st.altair_chart(grafik_kelompok(tren, jendela, dasar), width="stretch")
            tampil = tren.copy()
            for c in tampil.select_dtypes(include="number").columns:
                tampil[c] = tampil[c].round(2)
            st.dataframe(tampil, hide_index=True, width="stretch")
            st.caption("Ini menunjukkan perubahan pola pemakaian, bukan bukti penyebab atau jumlah penghematan yang pasti.")
    st.write("")
    with st.container(key="kartu_komp"):
        judul_kartu("Pembagian pemakaian", "Rata-rata 30 hari terakhir sebelum tanggal terpilih.")
        komposisi = riwayat.loc[:target - pd.Timedelta(days=1), kelompok].tail(30).mean().dropna()
        if komposisi.empty:
            st.info("Belum ada data untuk pembagian pemakaian.")
        else:
            comp = komposisi.rename_axis("Kelompok").reset_index(name="Rata-rata kWh/hari")
            pie = alt.Chart(comp).mark_arc(innerRadius=70, outerRadius=120).encode(
                theta="Rata-rata kWh/hari:Q",
                color=alt.Color("Kelompok:N", scale=alt.Scale(domain=list(comp["Kelompok"]),
                                                             range=WARNA_KELOMPOK[:len(comp)]),
                                legend=alt.Legend(orient="right", title=None)),
                tooltip=["Kelompok", alt.Tooltip("Rata-rata kWh/hari:Q", format=".2f")]).properties(height=300)
            st.altair_chart(rapikan(pie), width="stretch")


def halaman_riwayat(riwayat, target, batas, valid, kelompok):
    histori = valid.loc[:target - pd.Timedelta(days=1)]
    hari_boros = int((histori > batas).sum())
    total = int(histori.count())
    a, b, c = st.columns(3)
    with a:
        kartu_stat("Rata-rata 30 hari terakhir", f"{fmt(histori.tail(30).mean())} kWh")
    with b:
        kartu_stat("Konsumsi tertinggi", f"{fmt(histori.max())} kWh")
    with c:
        kartu_stat("Hari melewati batas", f"{hari_boros} hari",
                   f"{fmt(hari_boros / total * 100 if total else 0)}% dari {total} hari yang punya data")
    st.write("")
    with st.container(key="kartu_riwayat"):
        judul_kartu("Riwayat konsumsi harian", "120 hari terakhir sampai tanggal yang dipilih.")
        data = riwayat.loc[:target].copy().tail(120)
        data.index.name = "Tanggal"
        data["Status"] = np.where(data["kwh"].notna(),
                                  np.where(data["kwh"] > batas, "Melewati batas", "Di bawah batas"), "Tidak ada data")
        data = data.reset_index()
        data["Tanggal"] = data["Tanggal"].dt.strftime("%d-%m-%Y")
        st.dataframe(data.round(2), hide_index=True, width="stretch", height=420)
        st.download_button("Unduh tabel ini (CSV)", data.to_csv(index=False).encode("utf-8-sig"),
                           file_name="riwayat_konsumsi_listrik.csv", mime="text/csv")


def halaman_model(paket):
    mae, mae7, mae1 = paket.get("mae_uji"), paket.get("mae_baseline7"), paket.get("mae_baseline1")
    pres, rec = paket.get("presisi_uji"), paket.get("recall_uji")
    a, b, c = st.columns(3)
    with a:
        kartu_stat("Algoritma", paket["nama_model"], "Model yang menghitung perkiraan")
    with b:
        kartu_stat("Rata-rata meleset", f"{fmt(mae, 2)} kWh", f"{paket.get('n_uji', '?')} hari data uji")
    with c:
        kartu_stat("Pembanding: rata-rata 7 hari", f"{fmt(mae7, 2)} kWh", "Tanpa model, hanya rata-rata minggu lalu")
    st.write("")
    with st.container(key="kartu_model"):
        judul_kartu("Yang dipakai model")
        st.markdown("""
- Konsumsi kemarin dan 7 hari lalu.
- Rata-rata konsumsi 7 hari terakhir.
- Apakah tanggalnya akhir pekan.
- Bulan, untuk menangkap pola musim.""")
        judul_kartu("Seberapa bisa diandalkan peringatan hari boros?")
        st.markdown(f"""
- Dari semua peringatan yang muncul, sekitar {fmt(pres * 100 if pres is not None else None, 0)}% benar-benar hari boros (presisi {fmt(pres, 2)}).
- Dari semua hari boros yang sebenarnya, hanya sekitar {fmt(rec * 100 if rec is not None else None, 0)}% yang terdeteksi (recall {fmt(rec, 2)}). Jadi peringatan sering terlewat, dan hasilnya sebaiknya dibaca sebagai indikasi, bukan kepastian.""")
    st.write("")
    with st.container(key="kartu_batas"):
        judul_kartu("Keterbatasan")
        st.markdown(f"""
- Data berasal dari satu rumah tangga di Prancis (2006–2010), jadi tidak bisa langsung dipakai untuk rumah tangga Indonesia.
- Rata-rata meleset model {paket['nama_model']} ({fmt(mae, 2)} kWh) hampir sama dengan pembanding rata-rata 7 hari ({fmt(mae7, 2)} kWh); pembanding "kemarin saja" {fmt(mae1, 2)} kWh. Nilai tambah aplikasi ada pada peringatan, penjelasan, dan petunjuk kelompok, bukan pada akurasi yang lebih tinggi.
- Kisaran kemungkinan berasal dari sebaran meleset pada {paket.get('n_uji', '?')} hari uji, jadi hanya perkiraan kasar.
- Kelompok Laundry juga mencakup kulkas dan lampu. Kelompok Pemanas air & AC mencakup pemanas air dan AC. Kelompok Lainnya berisi peralatan yang tidak diukur terpisah.
- Petunjuk kelompok berdasarkan tren, bukan bukti sebab-akibat.""")
        st.caption(f"Model disimpan dengan scikit-learn {paket.get('versi_sklearn', 'tidak tercatat')}. "
                   "Pakai versi yang sama saat menjalankan ulang agar model terbaca dengan benar.")


# ------------------------------------------------------------------ utama
def main():
    paket = muat_model()
    fitur, kelompok = paket["fitur"], paket["kelompok"]
    jendela, dasar = paket["jendela"], paket["dasar"]

    with st.sidebar:
        st.markdown("<div class='merek'><span class='logo'><i></i><i></i><i></i></span>ListrikInsight</div>",
                    unsafe_allow_html=True)
        st.markdown("<div class='sisi-judul'>Menu</div>", unsafe_allow_html=True)
        halaman = st.radio("Menu", HALAMAN, key="nav", label_visibility="collapsed")

        st.markdown("<div class='sisi-judul'>Batas hari boros</div>", unsafe_allow_html=True)
        batas = st.slider("Batas hari boros (kWh/hari)", 10.0, 60.0, float(round(paket["batas"], 1)), 0.5,
                          label_visibility="collapsed",
                          help=f"Nilai awal: persentil ke-75 data latih ({paket['batas']:.2f} kWh).")
        st.caption("Perkiraan di atas angka ini dianggap boros. Batas bisa diubah tanpa melatih ulang model.")

        st.markdown("<div class='sisi-judul'>Data</div>", unsafe_allow_html=True)
        pakai_csv = st.toggle("Pakai file CSV sendiri", help="Bawaan: data satu rumah tangga di Prancis (UCI).")
        riwayat = None
        if not pakai_csv:
            riwayat = muat_riwayat_contoh()
        else:
            st.caption("Kolom yang dibutuhkan: tanggal, kwh, Dapur, Laundry, Pemanas air & AC, Lainnya.")
            file_csv = st.file_uploader("Pilih file CSV", type=["csv"], label_visibility="collapsed")
            if file_csv is not None:
                try:
                    riwayat = baca_riwayat(file_csv)
                except Exception as exc:
                    st.error(f"CSV tidak bisa dibaca: {exc}")

    if riwayat is None:
        st.markdown("<div class='judul'>ListrikInsight</div>", unsafe_allow_html=True)
        st.info("Unggah file CSV di panel sebelah kiri, atau matikan 'Pakai file CSV sendiri' untuk memakai data contoh.")
        return

    wajib = ["kwh"] + kelompok
    kurang = [c for c in wajib if c not in riwayat.columns]
    if kurang:
        st.error("Kolom ini belum ada di data: " + ", ".join(kurang))
        return
    if riwayat.empty or riwayat["kwh"].dropna().empty:
        st.warning("Data belum berisi nilai kWh yang valid.")
        return

    riwayat = riwayat.copy()
    riwayat[wajib] = riwayat[wajib].apply(pd.to_numeric, errors="coerce")
    valid = riwayat["kwh"].dropna()
    terakhir = valid.index.max()
    pilihan_min = (riwayat.index.min() + pd.Timedelta(days=40)).date()
    pilihan_max = (terakhir + pd.Timedelta(days=1)).date()
    if pilihan_min > pilihan_max:
        st.warning("Riwayat data terlalu pendek. Dibutuhkan sekitar 40 hari data.")
        return

    sub = {"Prediksi": "Perkiraan konsumsi listrik untuk satu hari dan apa yang memengaruhinya.",
           "Kelompok pemakaian": "Kelompok peralatan mana yang pemakaiannya naik belakangan ini.",
           "Riwayat": "Data konsumsi harian yang sudah tercatat.",
           "Tentang model": "Cara kerja, ketepatan, dan keterbatasan perkiraan."}[halaman]
    kj, kd = st.columns([2.2, 1])
    with kj:
        st.markdown(f"<div class='judul'>{halaman}</div><div class='judul-sub'>{sub}</div>", unsafe_allow_html=True)
    with kd:
        tanggal = st.date_input("Tanggal yang diperkirakan", value=pilihan_max, min_value=pilihan_min,
                                max_value=pilihan_max,
                                help="Perkiraan hanya memakai data sebelum tanggal ini. Pilih tanggal lampau "
                                     "untuk membandingkan perkiraan dengan konsumsi sebenarnya.")
    target = pd.Timestamp(tanggal)
    st.write("")

    if halaman == "Tentang model":
        halaman_model(paket)
        return
    if halaman == "Riwayat":
        halaman_riwayat(riwayat, target, batas, valid, kelompok)
        return

    tren = analisis_kelompok(riwayat, target, kelompok, jendela, dasar)
    naik = kelompok_naik(tren)
    if halaman == "Kelompok pemakaian":
        halaman_kelompok(riwayat, target, kelompok, jendela, dasar, tren, naik)
        return

    X = fitur_untuk(riwayat, target, fitur)
    if X.isna().any().any():
        st.warning("Data sebelum tanggal ini belum cukup. Dibutuhkan konsumsi kemarin, 7 hari lalu, "
                   "dan minimal 4 hari valid dalam 7 hari terakhir.")
        return
    prediksi = max(0.0, float(paket["model"].predict(X)[0]))
    q10, q90 = paket.get("galat_q10"), paket.get("galat_q90")
    rentang = (max(0.0, prediksi + q10), prediksi + q90) if q10 is not None and q90 is not None else None
    hasil = {
        "prediksi": prediksi, "rentang": rentang, "penjelasan": jelaskan_prediksi(paket, X),
        "naik": naik, "tren": tren,
        "aktual": riwayat["kwh"].get(target, np.nan),
        "kemarin": riwayat["kwh"].get(target - pd.Timedelta(days=1), np.nan),
    }
    halaman_prediksi(riwayat, target, batas, paket, hasil)

    st.markdown("<div class='kaki'>ListrikInsight · Proyek Akhir Machine Learning · "
                "Perkiraan berdasarkan pola riwayat, bukan pengukuran langsung.</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    main()