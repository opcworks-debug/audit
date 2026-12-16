"""calc.py - rumus-rumus kalkulator Man Hour dan USD per KG (Python murni, tanpa Streamlit)."""
from datetime import date

FIELDS = ["FTC", "MG", "Pult", "BMC SMC", "Roofing", "Assembly"]
HOURS_PER_MONTH = 173          # jam kerja standar per orang per bulan
BASES = ["Produksi", "Cost Control"]   # dua sumber tonase
TONASE_FIELDS = ["PULTRUSION", "BMC", "FTACKLE", "ASSY", "MG"]   # tonase per departemen
# pasangan field MP/Total Price dengan field tonase departemen (Roofing belum punya tonase)
TONASE_OF = {"FTC": "FTACKLE", "MG": "MG", "Pult": "PULTRUSION", "BMC SMC": "BMC", "Assembly": "ASSY"}
MONTHS = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
MON3 = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def period_for_cutoff(year, month):
    """Periode cut-off perusahaan: tanggal 21 bulan sebelumnya sampai tanggal 20 bulan terpilih.

    Mengembalikan (tanggal_awal, tanggal_akhir, jumlah_hari). Jumlah hari = selisih tanggal 20 ke tanggal 20
    (sama dengan jumlah hari dari tanggal 21 sampai 20 dihitung inklusif).
    """
    end = date(year, month, 20)
    py, pm = (year, month - 1) if month > 1 else (year - 1, 12)
    start = date(py, pm, 21)
    days = (end - date(py, pm, 20)).days
    return start, end, days


def selisih(a, b):
    """Selisih a dikurangi b."""
    return a - b


def pct(part, base):
    return None if not base else part / base * 100


def avg_mp(total_mp, days):
    """Rata-rata MP = total MP dibagi jumlah hari periode."""
    return None if days <= 0 else total_mp / days


def man_hour(avg):
    """Jam-orang per bulan = rata-rata MP x 173."""
    return None if avg is None else avg * HOURS_PER_MONTH


def tonase_per_mh(tonase, avg):
    """MAN HOUR per KG sesuai rumus pengguna: Tonase / (MP x 173)."""
    mh = man_hour(avg)
    return None if not mh or mh <= 0 or tonase <= 0 else tonase / mh


def mh_per_kg(tonase, avg):
    """Kebalikannya (jam-orang untuk 1 KG): (MP x 173) / Tonase."""
    mh = man_hour(avg)
    return None if mh is None or tonase <= 0 else mh / tonase


def usd_per_kg(price, tonase, kurs):
    """USD per KG = Total Price / tonase / kurs."""
    return None if tonase <= 0 or kurs <= 0 else price / tonase / kurs


def idn(x, d=2):
    """Format angka gaya Indonesia: 1.234,56. None ditampilkan sebagai tanda strip."""
    if x is None:
        return "-"
    s = "{:,.{d}f}".format(x, d=d)
    return s.replace(",", "X").replace(".", ",").replace("X", ".")
