"""Kalkulator Man Hour dan USD per KG (Streamlit).

1. Input tonase (Produksi dan Cost Control) -> selisih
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
    return container.number_input(label, min_value=0.0, value=0.0, step=step, format=fmt, key=key, help=help)


# ------------------------------------------------------------------ judul
st.markdown("### 🧮 Kalkulator Man Hour dan USD per KG")
st.caption("Isi langkah 1 sampai 4. Hasil MAN HOUR per KG dan USD per KG muncul otomatis di bagian bawah.")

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
    month = c1.selectbox("Bulan akhir periode (tanggal 20)", list(range(1, 13)), index=dm - 1, format_func=lambda m: C.MONTHS[m - 1], key="period_month")
    year = int(c2.number_input("Tahun", min_value=2020, max_value=2100, value=dy, step=1, key="period_year"))
    start, end, days = C.period_for_cutoff(year, month)
    if c3.checkbox("Ubah jumlah hari manual", key="manual_days"):
        days = int(c3.number_input("Jumlah hari periode", min_value=1, max_value=366, value=days, step=1, key="manual_days_val"))
    st.info("Periode: **%d %s %d sampai %d %s %d = %d hari**" % (start.day, C.MON3[start.month - 1], start.year, end.day, C.MON3[end.month - 1], end.year, days))

# ------------------------------------------------------------------ 1. tonase
with st.container(border=True):
    st.markdown("#### 1. Tonase (KG)")
    a, b = st.columns(2)
    ton = {"Produksi": num("Tonase Produksi (KG)", "ton_prod", 1000.0, container=a),
           "Cost Control": num("Tonase Cost Control (KG)", "ton_cc", 1000.0, container=b)}
    sel = C.selisih(ton["Produksi"], ton["Cost Control"])
    p = C.pct(sel, ton["Produksi"])
    m1, m2, m3 = st.columns(3)
    m1.metric("Selisih (Produksi dikurangi Cost Control)", idn(sel) + " KG", delta_color="off")
    m2.metric("Selisih terhadap Produksi", (idn(p) + " %") if p is not None else "-", delta_color="off")
    if not ton["Produksi"] and not ton["Cost Control"]:
        m3.metric("Keterangan", "Isi tonase", delta_color="off")
    elif sel > 0:
        m3.metric("Keterangan", "Produksi lebih besar", delta_color="off")
    elif sel < 0:
        m3.metric("Keterangan", "Cost Control lebih besar", delta_color="off")
    else:
        m3.metric("Keterangan", "Sama", delta_color="off")

    st.markdown("**Tonase per departemen (KG)**")
    tdept = {b: {} for b in BASES}
    for t in C.TONASE_FIELDS:
        a, b, c = st.columns(3)
        for col, bname in zip((a, b), BASES):
            tdept[bname][t] = num("%s %s (KG)" % (t, bname), "ton_%s_%s" % (t, bname), 1000.0, container=col)
        c.metric("Selisih %s (Produksi dikurangi Cost Control)" % t,
                 idn(C.selisih(tdept["Produksi"][t], tdept["Cost Control"][t])) + " KG")
    tsum = {bname: sum(tdept[bname].values()) for bname in BASES}
    for bname in BASES:
        d1, d2 = st.columns(2)
        d1.metric("Total tonase departemen (%s)" % bname, idn(tsum[bname]) + " KG")
        d2.metric("Selisih terhadap %s" % bname, idn(ton[bname] - tsum[bname]) + " KG",
                  help="Tonase %s dikurangi total tonase departemen" % bname)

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
        r["Tonase departemen %s (KG)" % bname] = idn(td)
        r["Tonase departemen %s ÷ (MP × 173)" % bname] = idn(C.tonase_per_mh(td or 0, a_), 4)
        ri["(MP × 173) ÷ Tonase departemen %s" % bname] = idn(C.mh_per_kg(td or 0, a_), 6)
    for bname in BASES:
        r["Tonase %s ÷ (MP × 173)" % bname] = idn(C.tonase_per_mh(ton[bname], a_), 4)
        ri["(MP × 173) ÷ Tonase %s" % bname] = idn(C.mh_per_kg(ton[bname], a_), 6)
    rows5.append(r)
    inv5.append(ri)
df5, df5i = pd.DataFrame(rows5), pd.DataFrame(inv5)
table(df5)
st.caption("Hasil rumus ini menunjukkan **KG per jam-orang** (semakin besar semakin produktif). "
           "Kolom Produksi dan Cost Control memakai total tonase masing-masing dibagi MP field.")
with st.expander("Kebalikannya: jam-orang untuk 1 KG, yaitu (MP × 173) ÷ Tonase"):
    table(df5i)

# ------------------------------------------------------------------ 6. USD per KG
st.markdown("#### 6. USD per KG")
st.caption("Rumus: Total Price ÷ tonase ÷ kurs dolar. Kolom tonase departemen memakai tonase field itu. "
           "Kolom Produksi dan Cost Control memakai total tonase, jadi nilai per field adalah kontribusinya dan TOTAL adalah jumlahnya.")
rows6 = []
for f in FIELDS + ["TOTAL"]:
    pr = price_tot if f == "TOTAL" else price[f]
    r = {"Field": f, "Total Price (Rp)": idn(pr, 0), "Total Price (USD)": idn(pr / kurs if kurs > 0 else None)}
    for bname in BASES:
        r["USD per KG (tonase departemen %s)" % bname] = idn(C.usd_per_kg(pr, tdept_of(f, bname) or 0, kurs), 4)
    for bname in BASES:
        r["USD per KG (tonase %s)" % bname] = idn(C.usd_per_kg(pr, ton[bname], kurs), 4)
    rows6.append(r)
df6 = pd.DataFrame(rows6)
table(df6)

# ------------------------------------------------------------------ ringkasan
st.markdown("#### Ringkasan")
bases4 = [("total departemen " + b, tsum[b]) for b in BASES] + [(b, ton[b]) for b in BASES]
for col, (bname, tv) in zip(st.columns(4), bases4):
    with col:
        st.markdown("**Dasar tonase %s**" % bname)
        x, y = st.columns(2)
        x.metric("MAN HOUR per KG", idn(C.tonase_per_mh(tv, avg_tot), 4), help="Tonase ÷ (MP × 173), dengan MP = total rata-rata MP semua field", delta_color="off")
        y.metric("USD per KG", idn(C.usd_per_kg(price_tot, tv, kurs), 4), help="Total Price ÷ tonase ÷ kurs", delta_color="off")
if not (ton["Produksi"] or ton["Cost Control"] or any(tsum.values())) or not avg_tot or not kurs:
    st.info("Lengkapi tonase, jumlah MP, Total Price, dan kurs agar semua hasil terisi (tanda - berarti belum bisa dihitung).")

# ------------------------------------------------------------------ unduh
q = lambda v: '"%s"' % str(v).replace('"', '""')
L = [";".join(q(x) for x in ["Periode", "%s sampai %s" % (start.isoformat(), end.isoformat()), "Jumlah hari", days]),
     ";".join(q(x) for x in ["Tonase Produksi (KG)", ton["Produksi"], "Tonase Cost Control (KG)", ton["Cost Control"], "Selisih (KG)", sel]),
     *[";".join(q(x) for t in C.TONASE_FIELDS for x in ("Tonase %s %s (KG)" % (t, b), tdept[b][t])) for b in BASES],
     ";".join(q(x) for x in ["Kurs (Rp per USD)", kurs]), ""]
for title, d in (("Rata-rata MP", df2), ("MAN HOUR per KG", df5), ("Kebalikan (jam per KG)", df5i), ("USD per KG", df6)):
    L.append(q(title))
    L.append(";".join(q(c) for c in d.columns))
    L += [";".join(q(v) for v in row) for row in d.itertuples(index=False)]
    L.append("")
st.download_button("⬇️ Unduh hasil (CSV)", ("\ufeff" + "\r\n".join(L)).encode("utf-8"), file_name="hasil-man-hour-usd-per-kg.csv", mime="text/csv")
