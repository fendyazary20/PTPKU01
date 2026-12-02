"""Smoke test UI TANPA Streamlit/Plotly asli: menjalankan app.py dan semua halaman dengan stub.

Menangkap kesalahan Python (nama, kolom DataFrame, logika) pada kode halaman memakai data nyata.
TIDAK menggantikan uji manual di browser (API widget asli tidak diverifikasi di sini).
Jalankan: python tests/smoke_ui_fake.py
"""
import glob
import os
import runpy
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


class Stop(Exception):
    pass


class SessionState(dict):
    __getattr__ = dict.get

    def __setattr__(self, k, v):
        self[k] = v


class Any:
    """Objek serba-bisa: dipanggil, konteks, atribut apa pun; widget mengembalikan nilai bawaan."""
    calls = []

    def __call__(self, *a, **k):
        return Any()

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        Any.calls.append(name)
        return Any()

    def __enter__(self): return self
    def __exit__(self, *a): return False
    def __iter__(self): return iter(())
    def __getitem__(self, k): return Any()

    # widget
    def columns(self, spec, **k): return [Any() for _ in range(spec if isinstance(spec, int) else len(spec))]
    def tabs(self, labels): return [Any() for _ in labels]
    def selectbox(self, label, options, index=0, **k): return list(options)[index]
    def radio(self, label, options, index=0, **k): return None if index is None else list(options)[index]
    def multiselect(self, label, options=None, default=None, **k): return list(default or [])
    def checkbox(self, label, value=False, **k): return value
    def number_input(self, label, min_value=None, max_value=None, value=1, **k): return value
    def text_input(self, label, value="", **k): return value
    def button(self, *a, **k): return False
    def form_submit_button(self, *a, **k): return False
    def download_button(self, *a, **k): return False
    def file_uploader(self, *a, **k): return None
    def data_editor(self, df, *a, **k): return df
    def stop(self): raise Stop()
    def rerun(self): raise Stop()


_any = Any()
st = types.ModuleType("streamlit")
st.session_state = SessionState()


def _cache(*a, **k):
    if len(a) == 1 and callable(a[0]) and not k:
        return a[0]
    return lambda f: f


_cache.clear = lambda: None
st.cache_data = _cache
st.__getattr__ = lambda name: getattr(_any, name)
st.sidebar = Any()
st.column_config = Any()
st.Page = lambda *a, **k: ("page", a, k)
st.navigation = lambda pages: types.SimpleNamespace(run=lambda: None, pages=pages)
for n in ("columns", "tabs", "selectbox", "radio", "multiselect", "checkbox", "number_input", "text_input", "button",
          "form_submit_button", "download_button", "file_uploader", "data_editor", "stop", "rerun"):
    setattr(st, n, getattr(_any, n))
sys.modules["streamlit"] = st

for name in ("plotly", "plotly.graph_objects", "plotly.subplots"):
    m = types.ModuleType(name)
    m.__getattr__ = lambda attr: Any()
    sys.modules[name] = m
sys.modules["plotly.subplots"].make_subplots = lambda *a, **k: Any()

from core import ui  # noqa: E402
from tests.sample_data import generate_sample_data  # noqa: E402

assert ui.get_raw() is None, "data tidak boleh termuat otomatis saat aplikasi dijalankan"
ui.set_raw(generate_sample_data(), "uji")
fails = 0


def run(path):
    global fails
    st.session_state["auth"] = {"name": "admin", "username": "admin"}
    try:
        runpy.run_path(os.path.join(ROOT, path), run_name="__main__")
        print(f"OK    {path}")
    except Stop:
        print(f"OK    {path} (st.stop)")
    except Exception as exc:  # noqa: BLE001
        fails += 1
        import traceback
        print(f"FAIL  {path}: {type(exc).__name__}: {exc}")
        traceback.print_exc()


run("app.py")
st.session_state.pop("auth", None)
try:  # layar login (belum masuk)
    runpy.run_path(os.path.join(ROOT, "app.py"), run_name="__main__")
    print("OK    [login] app.py (st.stop)")
except Stop:
    print("OK    [login] app.py (st.stop)")
except Exception as exc:  # noqa: BLE001
    fails += 1
    import traceback
    print(f"FAIL  [login] app.py: {type(exc).__name__}: {exc}")
    traceback.print_exc()
for p in sorted(glob.glob(os.path.join(ROOT, "pages", "p*.py"))):
    run(os.path.relpath(p, ROOT))
# tanpa data aktif -> halaman harus berhenti dengan pesan, bukan error
ui.clear_raw()
for p in ("pages/p01_beranda.py", "pages/p03_data_preparation.py", "pages/p07_clustering.py"):
    run(p)
print("GAGAL:", fails)
sys.exit(1 if fails else 0)
