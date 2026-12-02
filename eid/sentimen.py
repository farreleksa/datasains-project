"""
Model AI analisis sentimen teks berbahasa Indonesia.

Metode : TF-IDF (n-gram kata 1-2 + n-gram karakter 3-5) -> Linear SVM terkalibrasi (scikit-learn).
Data   : SmSA, IndoNLU (Wilie dkk., 2020), lisensi Apache-2.0. 11.000 latih, 1.260 validasi, 500 uji.
Label  : positive / neutral / negative -> ditampilkan sebagai Positif / Netral / Negatif.

Keterbatasan: SmSA sebagian besar berisi ulasan dan opini, bukan berita ekonomi. Akurasi pada judul
berita ekonomi harus divalidasi terpisah dengan label manual (lihat scripts/evaluasi_domain.py).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "models"
MODEL_PATH = MODEL_DIR / "sentimen.joblib"
METRIK_PATH = MODEL_DIR / "metrik_sentimen.json"
DOMAIN_PATH = MODEL_DIR / "metrik_domain_berita.json"

LABEL_ID = {"positive": "Positif", "neutral": "Netral", "negative": "Negatif"}
URUTAN = ["Positif", "Netral", "Negatif"]


def bersihkan(teks: str) -> str:
    """Preprocessing yang sama untuk data latih dan data berita."""
    teks = str(teks).lower()
    teks = re.sub(r"https?://\S+", " ", teks)
    teks = re.sub(r"[^0-9a-zà-ÿ,.%\- ]+", " ", teks)
    return re.sub(r"\s+", " ", teks).strip()


def tersedia() -> bool:
    return MODEL_PATH.exists()


_cache: dict = {}


def muat():
    if "model" not in _cache:
        import joblib
        _cache["model"] = joblib.load(MODEL_PATH)
    return _cache["model"]


def prediksi(teks: list[str]) -> list[dict]:
    """Kembalikan label dan probabilitas per kelas untuk setiap teks."""
    model = muat()
    bersih = [bersihkan(t) for t in teks]
    proba = model.predict_proba(bersih)
    kelas = [LABEL_ID[k] for k in model.classes_]
    hasil = []
    for p in proba:
        skor = dict(zip(kelas, (float(x) for x in p)))
        hasil.append({"label": max(skor, key=skor.get), "keyakinan": max(skor.values()), **skor})
    return hasil


def metrik() -> dict | None:
    return json.loads(METRIK_PATH.read_text(encoding="utf-8")) if METRIK_PATH.exists() else None


def metrik_domain() -> dict | None:
    return json.loads(DOMAIN_PATH.read_text(encoding="utf-8")) if DOMAIN_PATH.exists() else None
