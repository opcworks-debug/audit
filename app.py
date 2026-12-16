"""Kalkulator Man Hour dan USD per KG (Streamlit).

1. Input tonase per departemen (Produksi dan Cost Control) -> selisih
2. Input total MP per field -> rata-rata MP (total MP / jumlah hari periode cut-off tanggal 21 sampai 20)
3. Input Total Price per field
4. Input kurs dolar
5. Hasil MAN HOUR per KG  = Tonase / (MP x 173)
6. Hasil USD per KG       = Total Price / tonase / kurs
"""
from datetime import date

import pandas as pd
import streamlit as st

import calc as C
import db
import history
import store
from calc import idn

st.set_page_config(page_title="Kalkulator Man Hour dan USD per KG", page_icon="🧮", layout="wide")

FIELDS, BASES = C.FIELDS, C.BASES


def table(df):
    """Tabel statis dengan angka rata kanan; baris TOTAL ditebalkan."""
    first = df.columns[0]
    sty = (df.set_index(first).style
           .set_properties(**{"text-align": "right"})
           .apply(lambda r: ["font-weight:700" if str(r.name).startswith("TOTAL") else ""] * len(r), axis=1))
    st.table(sty)


def num(label, key, step, fmt="%.2f", help=None, container=st):
    st.session_state.setdefault(key, 0.0)
    return container.number_input(label, min_value=0.0, step=step, format=fmt, key=key, help=help)


# ------------------------------------------------------------------ judul
st.markdown("### 🧮 Kalkulator Man Hour dan USD per KG")
st.caption("Isi langkah 1 sampai 4. Hasil MAN HOUR per KG dan USD per KG muncul otomatis di bagian bawah.")

def rahasia(nama):
    try:
        return str(st.secrets.get(nama, ""))
    except FileNotFoundError:
        return ""


sandi = rahasia("APP_PASSWORD")
if sandi and not st.session_state.get("masuk"):
    isi = st.text_input("Kata sandi", type="password")
    if isi != sandi:
        if isi:
            st.error("Kata sandi salah.")
        st.stop()
    st.session_state["masuk"] = True
    st.rerun()

riwayat = db.Riwayat(rahasia("GITHUB_REPO"), rahasia("GITHUB_TOKEN"))


def terapkan(data, asal):
    for k in store.KEYS:           # isian yang tidak ada di data kembali ke awal
        st.session_state.pop(k, None)
    st.session_state.update(data)
    st.session_state["pesan"] = ("success", "Data %s sudah dibuka." % asal)


def buka_riwayat(row):
    try:
        data = store.loads(store.dumps(row["isian"]).encode())
    except ValueError:
        st.session_state["pesan"] = ("error", "Data riwayat ini tidak bisa dibuka.")
        return
    terapkan(data, "%s (disimpan %s)" % (row["periode"], row["waktu"]))


def muat_data():
    f = st.session_state.get("file_data")
    if f is None:
        return
    try:
        data = store.loads(f.getvalue())
    except ValueError:
        st.session_state["pesan"] = ("error", "File tidak bisa dibuka. Pilih file .json hasil tombol Simpan data.")
        return
    terapkan(data, "dari " + f.name)


with st.container(border=True):
    st.markdown("**Simpan dan buka data**")
    st.file_uploader("Buka data yang sudah disimpan (.json)", type=["json"], key="file_data", on_change=muat_data)
    if "pesan" in st.session_state:
        jenis, teks = st.session_state.pop("pesan")
        getattr(st, jenis)(teks)
    tempat_simpan = st.container()   # diisi setelah semua isian terbaca

if st.button("Reset semua isian"):
    for k in [k for k in st.session_state if k.split("_")[0] in ("ton", "mp", "price", "kurs", "manual")]:
        del st.session_state[k]
    st.rerun()

# ------------------------------------------------------------------ periode cut-off
today = date.today()
dm, dy = (today.month, today.year) if today.day > 20 else ((today.month - 1, today.year) if today.month > 1 else (12, today.year - 1))
with st.container(border=True):
    st.markdown("**Periode cut-off perusahaan** (tanggal 21 bulan sebelumnya sampai tanggal 20)")
    c1, c2, c3 = st.columns([2, 1, 2])
    st.session_state.setdefault("period_month", dm)
    st.session_state.setdefault("period_year", dy)
    month = c1.selectbox("Bulan akhir periode (tanggal 20)", list(range(1, 13)), format_func=lambda m: C.MONTHS[m - 1], key="period_month")
    year = int(c2.number_input("Tahun", min_value=2020, max_value=2100, step=1, key="period_year"))
    start, end, days = C.period_for_cutoff(year, month)
    if c3.checkbox("Ubah jumlah hari manual", key="manual_days"):
        st.session_state.setdefault("manual_days_val", days)
        days = int(c3.number_input("Jumlah hari periode", min_value=1, max_value=366, step=1, key="manual_days_val"))
    st.info("Periode: **%d %s %d sampai %d %s %d = %d hari**" % (start.day, C.MON3[start.month - 1], start.year, end.day, C.MON3[end.month - 1], end.year, days))

# ------------------------------------------------------------------ 1. tonase
with st.container(border=True):
    st.markdown("#### 1. Tonase per departemen (KG)")
    tdept = {b: {} for b in BASES}
    for t in C.TONASE_FIELDS:
        a, b, c = st.columns(3)
        for col, bname in zip((a, b), BASES):
            tdept[bname][t] = num("%s %s (KG)" % (t, bname), "ton_%s_%s" % (t, bname), 1000.0, container=col)
        c.metric("Selisih %s (Produksi dikurangi Cost Control)" % t,
                 idn(C.selisih(tdept["Produksi"][t], tdept["Cost Control"][t])) + " KG")
    tsum = {bname: sum(tdept[bname].values()) for bname in BASES}
    st.divider()
    sel = C.selisih(tsum["Produksi"], tsum["Cost Control"])
    d1, d2, d3 = st.columns(3)
    d1.metric("Total tonase Produksi", idn(tsum["Produksi"]) + " KG")
    d2.metric("Total tonase Cost Control", idn(tsum["Cost Control"]) + " KG")
    d3.metric("Selisih total (Produksi dikurangi Cost Control)", idn(sel) + " KG")

# ------------------------------------------------------------------ 2. MP
with st.container(border=True):
    st.markdown("#### 2. Jumlah MP per field")
    st.caption("Isi total MP (jumlah hari-orang) selama periode untuk tiap field. Rata-rata MP = total MP dibagi jumlah hari periode (%d hari)." % days)
    cols = st.columns(3)
    mp = {f: num("Total MP %s" % f, "mp_" + f, 1.0, container=cols[i % 3]) for i, f in enumerate(FIELDS)}
    avg = {f: C.avg_mp(mp[f], days) for f in FIELDS}
    avg_tot = sum(v for v in avg.values() if v is not None)
    df2 = pd.DataFrame([{"Field": f, "Total MP": idn(mp[f]), "Jumlah hari": days, "Rata-rata MP": idn(avg[f])} for f in FIELDS]
                       + [{"Field": "TOTAL", "Total MP": idn(sum(mp.values())), "Jumlah hari": days, "Rata-rata MP": idn(avg_tot)}])
    table(df2)

# ------------------------------------------------------------------ 3. Total Price
with st.container(border=True):
    st.markdown("#### 3. Total Price per field (Rp)")
    cols = st.columns(3)
    price = {f: num("Total Price %s (Rp)" % f, "price_" + f, 1_000_000.0, container=cols[i % 3]) for i, f in enumerate(FIELDS)}
    price_tot = sum(price.values())
    st.caption("Total Price seluruh field: **Rp %s**" % idn(price_tot, 0))

# ------------------------------------------------------------------ 4. kurs
with st.container(border=True):
    st.markdown("#### 4. Kurs dolar")
    kurs = num("Kurs (Rp per 1 USD)", "kurs", 50.0, help="Contoh: 16.000 berarti 1 USD = Rp 16.000")

# ------------------------------------------------------------------ 5. MAN HOUR per KG
st.divider()
st.markdown("### Hasil")
st.caption("Tonase departemen dipasangkan dengan field MP: FTC = FTACKLE, Pult = PULTRUSION, BMC SMC = BMC, Assembly = ASSY, MG = MG. "
           "Roofing belum punya tonase, jadi hasilnya tanda -. Baris TOTAL memakai total tonase departemen. Setiap departemen punya angka Produksi dan Cost Control sendiri.")


def tdept_of(f, bname):
    if f == "TOTAL":
        return tsum[bname]
    k = C.TONASE_OF.get(f)
    return tdept[bname][k] if k else None


st.markdown("#### 5. MAN HOUR per KG")
st.caption("Rumus: Tonase ÷ (MP × 173). MP adalah rata-rata MP dari langkah 2, 173 adalah jam kerja standar per bulan.")
rows5, inv5 = [], []
for f in FIELDS + ["TOTAL"]:
    a_ = avg_tot if f == "TOTAL" else avg[f]
    mpv = sum(mp.values()) if f == "TOTAL" else mp[f]
    r = {"Field": f, "Total MP": idn(mpv), "Rata-rata MP": idn(a_), "Jam kerja (MP × 173)": idn(C.man_hour(a_))}
    ri = {"Field": f, "Jam kerja (MP × 173)": idn(C.man_hour(a_))}
    for bname in BASES:
        td = tdept_of(f, bname)
        r["Tonase %s (KG)" % bname] = idn(td)
        r["Tonase %s ÷ (MP × 173)" % bname] = idn(C.tonase_per_mh(td or 0, a_), 4)
        ri["(MP × 173) ÷ Tonase %s" % bname] = idn(C.mh_per_kg(td or 0, a_), 6)
    rows5.append(r)
    inv5.append(ri)
df5, df5i = pd.DataFrame(rows5), pd.DataFrame(inv5)
table(df5)
st.caption("Hasil rumus ini menunjukkan **KG per jam-orang** (semakin besar semakin produktif).")
with st.expander("Kebalikannya: jam-orang untuk 1 KG, yaitu (MP × 173) ÷ Tonase"):
    table(df5i)

# ------------------------------------------------------------------ 6. USD per KG
st.markdown("#### 6. USD per KG")
st.caption("Rumus: Total Price ÷ tonase departemen ÷ kurs dolar. Baris TOTAL memakai total tonase semua departemen.")
rows6 = []
for f in FIELDS + ["TOTAL"]:
    pr = price_tot if f == "TOTAL" else price[f]
    r = {"Field": f, "Total Price (Rp)": idn(pr, 0), "Total Price (USD)": idn(pr / kurs if kurs > 0 else None)}
    for bname in BASES:
        r["USD per KG (tonase %s)" % bname] = idn(C.usd_per_kg(pr, tdept_of(f, bname) or 0, kurs), 4)
    rows6.append(r)
df6 = pd.DataFrame(rows6)
table(df6)

# ------------------------------------------------------------------ ringkasan
st.markdown("#### Ringkasan")
for col, bname in zip(st.columns(2), BASES):
    tv = tsum[bname]
    with col:
        st.markdown("**Dasar tonase %s**" % bname)
        x, y = st.columns(2)
        x.metric("MAN HOUR per KG", idn(C.tonase_per_mh(tv, avg_tot), 4), help="Tonase ÷ (MP × 173), dengan MP = total rata-rata MP semua field", delta_color="off")
        y.metric("USD per KG", idn(C.usd_per_kg(price_tot, tv, kurs), 4), help="Total Price ÷ tonase ÷ kurs", delta_color="off")
if not any(tsum.values()) or not avg_tot or not kurs:
    st.info("Lengkapi tonase, jumlah MP, Total Price, dan kurs agar semua hasil terisi (tanda - berarti belum bisa dihitung).")

# ------------------------------------------------------------------ unduh
q = lambda v: '"%s"' % str(v).replace('"', '""')
L = [";".join(q(x) for x in ["Periode", "%s sampai %s" % (start.isoformat(), end.isoformat()), "Jumlah hari", days]),
     ";".join(q(x) for x in ["Total tonase Produksi (KG)", tsum["Produksi"], "Total tonase Cost Control (KG)", tsum["Cost Control"], "Selisih (KG)", sel]),
     *[";".join(q(x) for t in C.TONASE_FIELDS for x in ("Tonase %s %s (KG)" % (t, b), tdept[b][t])) for b in BASES],
     ";".join(q(x) for x in ["Kurs (Rp per USD)", kurs]), ""]
for title, d in (("Rata-rata MP", df2), ("MAN HOUR per KG", df5), ("Kebalikan (jam per KG)", df5i), ("USD per KG", df6)):
    L.append(q(title))
    L.append(";".join(q(c) for c in d.columns))
    L += [";".join(q(v) for v in row) for row in d.itertuples(index=False)]
    L.append("")
st.download_button("⬇️ Unduh hasil (CSV)", ("\ufeff" + "\r\n".join(L)).encode("utf-8"), file_name="hasil-man-hour-usd-per-kg.csv", mime="text/csv")

periode = "%d-%02d" % (year, month)
with tempat_simpan:
    catatan = st.text_input("Catatan (boleh kosong)", key="catatan", max_chars=200)
    if st.button("💾 Simpan ke server", type="primary"):
        isian = {k: st.session_state[k] for k in store.KEYS if k in st.session_state}
        try:
            riwayat.simpan(periode, catatan, isian)
            st.success("Data periode %s sudah disimpan." % periode)
        except Exception as e:
            st.error("Gagal menyimpan: %s" % e)
    if not riwayat.online:
        st.warning("GitHub belum disambungkan. Data tersimpan di file riwayat.json di server aplikasi, "
                   "yang di Streamlit Cloud bisa hilang saat aplikasi dimulai ulang. Lihat README.")
    st.download_button("Unduh cadangan (.json)", store.dumps(st.session_state),
                       file_name="data-%s.json" % periode, mime="application/json")

# ------------------------------------------------------------------ riwayat
st.divider()
st.markdown("### Riwayat")
try:
    semua = riwayat.semua()
except Exception as e:
    semua = None
    st.error("Riwayat tidak bisa diambil: %s" % e)
if semua == []:
    st.info("Belum ada data tersimpan.")
if semua:
    baris = [{"Periode": r["periode"], "Disimpan": r["waktu"], "Catatan": r["catatan"] or "",
              **history.ringkasan(r["isian"])} for r in semua]
    st.dataframe(pd.DataFrame(baris), hide_index=True)
    # grafik memakai simpanan terakhir tiap periode
    terakhir = {}
    for r in baris:
        terakhir.setdefault(r["Periode"], r)
    grafik = pd.DataFrame([terakhir[p] for p in sorted(terakhir)]).set_index("Periode")
    for judul in ("Tonase %s (KG)", "MAN HOUR per KG %s", "USD per KG %s"):
        st.markdown("**%s**" % (judul % "").replace("  ", " ").strip())
        st.line_chart(grafik[[judul % b for b in BASES]].astype(float))
    pilih = st.selectbox("Buka data lama", range(len(semua)),
                         format_func=lambda i: "%s | %s | %s" % (semua[i]["periode"], semua[i]["waktu"], semua[i]["catatan"] or "-"))
    st.button("Buka data ini", on_click=buka_riwayat, args=(semua[pilih],))
