"""Engine Validasi Alokasi Manpower (Streamlit).

Unggah file Excel alokasi manpower, lalu aplikasi menghitung rata-rata manpower per sheet dari
kolom tanggal dan memvalidasi angka serta rumus seperti auditor.
"""
import hashlib

import pandas as pd
import streamlit as st

import engine as E

st.set_page_config(page_title="Engine Validasi Alokasi Manpower", page_icon="📊", layout="wide")

SEV = {"bad": "Perlu diperbaiki", "warn": "Perlu dicek", "info": "Info", "ok": "Lolos"}
ICON = {"bad": "🔴", "warn": "🟡", "info": "🔵", "ok": "🟢"}
LBL = {"a": "Sel", "name": "Nama", "day": "Tanggal", "sheet": "Nilai di sheet", "hitung": "Hitung ulang", "cc": "Cost center",
       "kolom": "Kolom", "rumus": "Rumus", "baris": "Jangkauan rumus", "seharusnya": "Seharusnya", "v": "Nilai",
       "departemen": "Departemen", "hasil": "Hasil", "teks": "Isi", "manDays": "Hari-orang", "row": "Baris"}


def f2(v):
    return ("%.2f" % v).replace(".", ",")


@st.cache_data(show_spinner="Membaca dan memvalidasi file...")
def analyze(raw: bytes, name: str):
    return E.analyze_workbook(raw, name)


def day_labels(s, p):
    days = s["days"]
    flip = next((i for i in range(1, len(days)) if days[i] < days[i - 1]), -1)
    return [("%d %s" % (d, p["startMonth"] if i < flip else p["endMonth"])) if (p and flip > 0) else str(d)
            for i, d in enumerate(days)]


def ex_line(o):
    return " · ".join("%s: %s" % (LBL.get(k, k), v) for k, v in o.items())


def build_csv(R, chosen, A):
    q = lambda v: '"%s"' % str(v).replace('"', '""')
    L = [";".join(q(x) for x in ["Sheet", "Orang (MP)", "Hari-orang", "Hari kerja per orang", "MP per hari kerja",
                                  "MP per hari kalender", "Hari aktif", "Jumlah hari", "MP tertinggi", "Ikut total"])]
    names = {s["name"] for s in chosen}
    for s in R["sheets"]:
        L.append(";".join(q(x) for x in [s["name"], s["headcount"], s["manDays"], f2(s["avgPerPerson"]), f2(s["avgActive"]),
                                         f2(s["avgCal"]), s["activeDays"], s["D"], s["max"]["v"], "ya" if s["name"] in names else "tidak"]))
    if A:
        L.append(";".join(q(x) for x in ["TOTAL terpilih", A["headcount"], A["manDays"], f2(A["avgPerPerson"]), f2(A["avgActive"]),
                                         f2(A["avgCal"]), A["activeDays"], A["days"] if isinstance(A["days"], int) else len(A["days"]), A["max"]["v"], ""]))
    L.append("")
    L.append(";".join(q(x) for x in ["Tingkat", "Temuan", "Sheet"]))
    for g in R["grouped"]:
        L.append(";".join(q(x) for x in [SEV[g["sev"]], g["title"], ", ".join(g["sheets"])]))
    return ("\ufeff" + "\r\n".join(L)).encode("utf-8")


# ------------------------------------------------------------------ halaman
st.markdown("### 📊 Engine Validasi Alokasi Manpower")
st.caption("Rata-rata manpower per sheet dihitung ulang dari kolom tanggal (21 sampai 20), lalu divalidasi seperti auditor.")

up = st.file_uploader("Pilih file Alokasi Manpower (.xlsx)", type=["xlsx", "xlsm"])
if up is None:
    st.info("Unggah file Excel alokasi manpower. Hasil rata-rata langsung muncul.")
    with st.expander("Cara menghitung"):
        st.markdown(
            "- **Hari-orang**: jumlah seluruh tanda 1 pada kolom tanggal (semua cost center dan shift).\n"
            "- **MP per hari**: hari-orang pada satu tanggal.\n"
            "- **Rata-rata MP per hari kerja**: hari-orang dibagi jumlah hari yang MP-nya lebih dari 0.\n"
            "- **Rata-rata MP per hari kalender**: hari-orang dibagi jumlah hari pada periode.\n"
            "- **Hari kerja per orang**: hari-orang dibagi jumlah orang di sheet. Orang tanpa nama yang punya tanda kehadiran tetap dihitung.")
    st.stop()

raw = up.getvalue()
try:
    R = analyze(raw, up.name)
except Exception as e:  # file rusak atau bukan Excel
    st.error("Gagal membaca file: %s" % e)
    st.stop()
if not R["sheets"]:
    st.error('Tidak ada sheet alokasi manpower (dengan header "Nama Karyawan" dan kolom tanggal).')
    st.stop()

p = R["period"]
extra = []
if R["hidden"]:
    extra.append("%d sheet tersembunyi dilewati" % len(R["hidden"]))
if R["ignored"]:
    extra.append("%d sheet bukan alokasi diabaikan" % len(R["ignored"]))
st.caption("%s · %s · %d sheet dibaca%s" % (
    R["file"],
    ("periode %d %s sampai %d %s (dari %s)" % (p["startDay"], p["startMonth"], p["endDay"], p["endMonth"], p["source"])) if p else "periode tidak terbaca",
    len(R["sheets"]), (", " + ", ".join(extra)) if extra else ""))

names = [s["name"] for s in R["sheets"]]
default = [s["name"] for s in R["sheets"] if not s.get("autoExclude")]
sel = st.multiselect("Sheet yang ikut total", names, default=default, key="sel_" + hashlib.md5(raw).hexdigest()[:8])
for s in R["sheets"]:
    if s.get("autoExclude"):
        st.warning("Sheet **%s** otomatis dikeluarkan dari total karena seluruh karyawannya juga ada di **%s**. "
                   "Tambahkan lewat kotak di atas bila memang harus ikut." % (s["name"], s["dupOf"]))
chosen = [s for s in R["sheets"] if s["name"] in sel]
A = E.aggregate(chosen)
if not A:
    st.warning("Pilih minimal satu sheet.")
    st.stop()

n = {"bad": 0, "warn": 0, "info": 0}
for g in R["grouped"]:
    n[g["sev"]] += 1
c1, c2, c3, c4 = st.columns(4)
c1.metric("Rata-rata MP per hari kerja", f2(A["avgActive"]), "dari %d hari ada pekerjanya" % A["activeDays"], delta_color="off")
c2.metric("Rata-rata MP per hari kalender", f2(A["avgCal"]), "dibagi %d hari periode" % len(A["daily"]), delta_color="off")
c3.metric("Total hari-orang", "{:,}".format(int(A["manDays"])).replace(",", "."), "%d orang, rata-rata %s hari per orang" % (A["headcount"], f2(A["avgPerPerson"])), delta_color="off")
c4.metric("Temuan audit", n["bad"] + n["warn"] + n["info"], "%d diperbaiki · %d dicek · %d info" % (n["bad"], n["warn"], n["info"]), delta_color="off")

# ---- tabel rata-rata per sheet
st.markdown("#### Rata-rata manpower per sheet")
rows = []
for s in R["sheets"]:
    bad = sum(1 for c in s["checks"] if c["sev"] == "bad")
    warn = sum(1 for c in s["checks"] if c["sev"] == "warn")
    rows.append({"Sheet": s["name"], "Ikut total": s["name"] in sel, "Orang (MP)": s["headcount"], "Hari-orang": s["manDays"],
                 "Hari kerja per orang": s["avgPerPerson"], "MP per hari kerja": s["avgActive"], "MP per hari kalender": s["avgCal"],
                 "Hari aktif": "%d / %d" % (s["activeDays"], s["D"]), "MP tertinggi": s["max"]["v"],
                 "Perlu diperbaiki": bad, "Perlu dicek": warn,
                 "Catatan": "kosong" if s["empty"] else ("duplikat dari " + s["dupOf"]) if s.get("autoExclude") else ""})
rows.append({"Sheet": "TOTAL (sheet terpilih)", "Ikut total": True, "Orang (MP)": A["headcount"], "Hari-orang": A["manDays"],
             "Hari kerja per orang": A["avgPerPerson"], "MP per hari kerja": A["avgActive"], "MP per hari kalender": A["avgCal"],
             "Hari aktif": "%d / %d" % (A["activeDays"], len(A["daily"])), "MP tertinggi": A["max"]["v"],
             "Perlu diperbaiki": n["bad"], "Perlu dicek": n["warn"], "Catatan": ""})
fmt2 = st.column_config.NumberColumn(format="%.2f")
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
             column_config={"Hari kerja per orang": fmt2, "MP per hari kerja": fmt2, "MP per hari kalender": fmt2,
                            "Ikut total": st.column_config.CheckboxColumn(disabled=True)})
st.caption("Angka dihitung dari kolom tanggal. Atur sheet yang ikut total lewat kotak pilihan di atas tabel.")

# ---- grafik
left, right = st.columns(2)
with left:
    st.markdown("#### Perbandingan antar sheet")
    basis = st.radio("Dasar rata-rata", ["Per hari kerja", "Per hari kalender"], horizontal=True, label_visibility="collapsed")
    key = "avgActive" if basis == "Per hari kerja" else "avgCal"
    bars = pd.DataFrame({"Sheet": [s["name"] for s in chosen if not s["empty"]],
                         "Rata-rata MP": [round(s[key], 2) for s in chosen if not s["empty"]]})
    if len(bars):
        st.bar_chart(bars, x="Sheet", y="Rata-rata MP", horizontal=True, sort="-Rata-rata MP")
    else:
        st.caption("Belum ada data.")
with right:
    st.markdown("#### MP per hari")
    opts = ["Semua sheet terpilih"] + [s["name"] for s in R["sheets"] if not s["empty"]]
    pick = st.selectbox("Sheet untuk grafik harian", opts, label_visibility="collapsed")
    src = A if pick == opts[0] else next(s for s in R["sheets"] if s["name"] == pick)
    base = R["sheets"][0]
    dd = pd.DataFrame({"Tanggal": day_labels(base, p), "MP": src["daily"]})
    st.bar_chart(dd, x="Tanggal", y="MP", sort=False)
    stt = E.stats(src["daily"])
    st.caption("Tertinggi %d orang, terendah di hari kerja %d orang, %d dari %d hari ada pekerjanya." % (
        stt["max"]["v"], stt["minActive"]["v"], stt["activeDays"], stt["days"]))

# ---- validasi audit
st.markdown("#### Validasi audit")
st.caption("Setiap angka dihitung ulang dari kolom tanggal lalu dibandingkan dengan total dan rumus yang ada di Excel.")
if not R["grouped"]:
    st.success("Tidak ada temuan.")
for g in R["grouped"]:
    with st.expander("%s %s: %s" % (ICON[g["sev"]], SEV[g["sev"]], g["title"])):
        st.markdown("**Sheet:** " + ", ".join(g["sheets"]))
        if g["detail"]:
            st.write(g["detail"])
        if g["examples"]:
            st.markdown("Contoh (dari sheet %s):" % g["sheets"][0])
            st.markdown("\n".join("- " + ex_line(e) for e in g["examples"]))
okk = {}
for x in R["passed"]:
    okk.setdefault(x["title"].split("(")[0].strip(), []).append(x["sheet"])
with st.expander("🟢 %d pemeriksaan lolos (%d jenis)" % (len(R["passed"]), len(okk))):
    st.markdown("\n".join("- %s: %s" % (k, ", ".join(v)) for k, v in okk.items()))

# ---- detail per sheet
st.markdown("#### Detail per sheet")
for s in R["sheets"]:
    if s["empty"]:
        continue
    with st.expander("%s · %d orang · rata-rata %s MP per hari kerja" % (s["name"], s["headcount"], f2(s["avgActive"]))):
        t1, t2, t3, t4 = st.tabs(["Per cost center", "DL/IDL dan shift", "MP per tanggal", "Karyawan"])
        with t1:
            st.dataframe(pd.DataFrame([{"Cost center": c["label"], "Hari-orang": c["manDays"], "MP per hari kerja": round(c["avgActive"], 2),
                                        "MP per hari kalender": round(c["avgCal"], 2)} for c in s["byCC"]]), hide_index=True, width="stretch")
        with t2:
            st.dataframe(pd.DataFrame([{"Jenis": c["label"], "Orang": c["heads"], "Hari-orang": c["manDays"], "MP per hari kerja": round(c["avgActive"], 2)}
                                       for c in s["byDL"]]), hide_index=True, width="stretch")
            if s["byShift"]:
                st.dataframe(pd.DataFrame([{"Shift": c["label"], "Hari-orang": c["manDays"]} for c in s["byShift"]]), hide_index=True, width="stretch")
        with t3:
            st.dataframe(pd.DataFrame({"Tanggal": day_labels(s, p), "MP": s["daily"]}), hide_index=True, width="stretch")
        with t4:
            emp = sorted(s["employees"], key=lambda e: -e["manDays"])
            st.dataframe(pd.DataFrame([{"Nama": e["name"], "Cost center": e["cc"] or "-", "DL/IDL": e["dl"] or "-",
                                        "Hari kerja": e["activeDays"], "Hari-orang": e["manDays"]} for e in emp]), hide_index=True, width="stretch")

st.download_button("⬇️ Unduh CSV (ringkasan dan temuan)", build_csv(R, chosen, A), file_name="hasil-validasi-manpower.csv", mime="text/csv")
st.caption("File diproses di server aplikasi ini hanya selama sesi Anda dan tidak disimpan oleh aplikasi.")
