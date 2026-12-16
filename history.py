"""Ringkasan satu data tersimpan, dipakai di bagian Riwayat."""
import calc as C


def ringkasan(isian):
    if isian.get("manual_days") and "manual_days_val" in isian:
        days = isian["manual_days_val"]
    else:
        days = C.period_for_cutoff(isian["period_year"], isian["period_month"])[2]
    avg = sum(C.avg_mp(isian.get("mp_" + f, 0.0), days) or 0 for f in C.FIELDS)
    price = sum(isian.get("price_" + f, 0.0) for f in C.FIELDS)
    out = {}
    for b in C.BASES:
        ton = sum(isian.get("ton_%s_%s" % (t, b), 0.0) for t in C.TONASE_FIELDS)
        out["Tonase %s (KG)" % b] = ton
        out["MAN HOUR per KG %s" % b] = C.tonase_per_mh(ton, avg)
        out["USD per KG %s" % b] = C.usd_per_kg(price, ton, isian.get("kurs", 0.0))
    return out
