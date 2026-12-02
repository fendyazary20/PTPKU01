"""Login satu akun dan penyamaran NIK/nama.

Autentikasi memakai PBKDF2-HMAC-SHA256 dari pustaka standar. Kata sandi bawaan
hanya untuk demo; ganti lewat variabel lingkungan PKU_USERNAME dan PKU_PASSWORD. Tidak ada data yang dikirim ke layanan eksternal.
"""
from __future__ import annotations

import hashlib
import hmac
import os

import pandas as pd

_ITER = 120_000
DEFAULT_USERNAME, DEFAULT_PASSWORD = "admin", "admin123"


def _hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), _ITER).hex()


def load_users(env=None) -> dict:
    """Satu akun login. Ubah lewat PKU_USERNAME dan PKU_PASSWORD (variabel lingkungan)."""
    env = os.environ if env is None else env
    uname = env.get("PKU_USERNAME", DEFAULT_USERNAME).strip().lower()
    pw = env.get("PKU_PASSWORD", DEFAULT_PASSWORD)
    salt = f"pku1-{uname}"
    return {uname: {"name": uname, "salt": salt, "hash": _hash(pw, salt)}}


def using_default_passwords(env=None) -> bool:
    env = os.environ if env is None else env
    return "PKU_PASSWORD" not in env


def verify(username: str, password: str, users=None):
    """Kembalikan dict {name, username} bila kredensial benar, selain itu None."""
    users = users or load_users()
    u = users.get((username or "").strip().lower())
    if not u:
        _hash(password or "", "dummy")  # samakan waktu respons
        return None
    if hmac.compare_digest(_hash(password or "", u["salt"]), u["hash"]):
        return {"name": u["name"], "username": username.strip().lower()}
    return None


def mask_nik(v) -> str:
    s = "" if v is None else str(v)
    return "*" * max(len(s) - 3, 3) + s[-3:] if len(s) > 3 else "***"


def mask_name(v) -> str:
    s = "" if v is None else str(v)
    return " ".join(w[0] + "*" * min(len(w) - 1, 4) for w in s.split()) or "***"


def apply_mask(df: pd.DataFrame, cols=("NIK", "NAMA")) -> pd.DataFrame:
    """Salinan df dengan kolom NIK/NAMA disamarkan (bila ada)."""
    out = df.copy()
    if "NIK" in cols and "NIK" in out.columns:
        out["NIK"] = out["NIK"].map(mask_nik)
    if "NAMA" in cols and "NAMA" in out.columns:
        out["NAMA"] = out["NAMA"].map(mask_name)
    return out
