"""Format angka/tanggal gaya Indonesia (1.234,5). Dipakai dashboard DAN laporan."""
from __future__ import annotations

import math


def fmt_num(x, decimals: int = 1) -> str:
    """Format angka: pemisah ribuan titik, desimal koma. None/NaN -> '-'."""
    if x is None:
        return "-"
    try:
        xf = float(x)
    except (TypeError, ValueError):
        return str(x)
    if math.isnan(xf) or math.isinf(xf):
        return "-"
    s = f"{xf:,.{decimals}f}"
    return s.replace(",", "\u0001").replace(".", ",").replace("\u0001", ".")


def fmt_int(x) -> str:
    return fmt_num(x, 0)


def fmt_pct(x, decimals: int = 1) -> str:
    s = fmt_num(x, decimals)
    return s if s == "-" else s + "%"


def fmt_date(ts) -> str:
    """Tanggal -> DD/MM/YYYY."""
    if ts is None:
        return "-"
    try:
        return ts.strftime("%d/%m/%Y")
    except (AttributeError, ValueError):
        return "-"
