"""Simpan dan buka isian sebagai file JSON."""
import json

import calc as C

KEYS = (["period_month", "period_year", "manual_days", "manual_days_val", "kurs"]
        + ["ton_%s_%s" % (t, b) for t in C.TONASE_FIELDS for b in C.BASES]
        + ["%s_%s" % (p, f) for p in ("mp", "price") for f in C.FIELDS])
# batas untuk isian bilangan bulat; isian lain minimal 0
LIMITS = {"period_month": (1, 12), "period_year": (2020, 2100), "manual_days_val": (1, 366)}


def dumps(state):
    return json.dumps({k: state[k] for k in KEYS if k in state}, indent=2)


def loads(raw):
    """Kembalikan isian yang sah dari isi file; ValueError jika file bukan data aplikasi ini."""
    data = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(data, dict) or not any(k in data for k in KEYS):
        raise ValueError("bukan file data aplikasi ini")
    out = {}
    for k in KEYS:
        if k not in data:
            continue
        v = data[k]
        if k == "manual_days":
            out[k] = bool(v)
            continue
        lo, hi = LIMITS.get(k, (0, float("inf")))
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
            raise ValueError("isian %s tidak sah" % k)
        out[k] = int(v) if k in LIMITS else float(v)
    return out
