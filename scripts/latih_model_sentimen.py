"""
Melatih model AI sentimen dan menyimpan model + metrik evaluasi.

Jalankan dari folder utama repo:  python scripts/latih_model_sentimen.py
Butuh internet sekali untuk mengunduh dataset SmSA (IndoNLU) dari GitHub; hasil unduhan disimpan
di data/raw/sentimen/ sehingga pelatihan berikutnya bisa offline.
"""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
import requests
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.pipeline import make_pipeline, make_union
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from eid.sentimen import LABEL_ID, METRIK_PATH, MODEL_DIR, MODEL_PATH, bersihkan  # noqa: E402

URL = "https://raw.githubusercontent.com/IndoNLP/indonlu/master/dataset/smsa_doc-sentiment-prosa/{}_preprocess.tsv"
RAW = ROOT / "data" / "raw" / "sentimen"


def unduh(bagian: str) -> pd.DataFrame:
    RAW.mkdir(parents=True, exist_ok=True)
    f = RAW / f"smsa_{bagian}.tsv"
    if not f.exists():
        r = requests.get(URL.format(bagian), timeout=60)
        r.raise_for_status()
        f.write_bytes(r.content)
    return pd.read_csv(f, sep="\t", header=None, names=["teks", "label"], quoting=3)


def bangun_model():
    fitur = make_union(
        TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, max_features=60000),
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3, sublinear_tf=True, max_features=60000),
    )
    svm = LinearSVC(C=0.5, class_weight="balanced")
    return make_pipeline(fitur, CalibratedClassifierCV(svm, cv=3))


def main() -> None:
    t0 = time.time()
    latih, valid, uji = unduh("train"), unduh("valid"), unduh("test")
    for d in (latih, valid, uji):
        d["teks"] = d["teks"].map(bersihkan)

    model = bangun_model()
    model.fit(pd.concat([latih.teks, valid.teks]), pd.concat([latih.label, valid.label]))

    y_pred = model.predict(uji.teks)
    labels = ["positive", "neutral", "negative"]
    rep = classification_report(uji.label, y_pred, labels=labels, output_dict=True, zero_division=0)
    cm = confusion_matrix(uji.label, y_pred, labels=labels)

    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_PATH, compress=3)
    metrik = {
        "dilatih_pada": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "metode": "TF-IDF (n-gram kata 1-2 + karakter 3-5) + Linear SVM terkalibrasi",
        "dataset": "SmSA IndoNLU (Apache-2.0)",
        "jumlah_latih": int(len(latih) + len(valid)),
        "jumlah_uji": int(len(uji)),
        "distribusi_latih": {LABEL_ID[k]: int(v) for k, v in pd.concat([latih.label, valid.label]).value_counts().items()},
        "akurasi": round(accuracy_score(uji.label, y_pred), 4),
        "f1_makro": round(f1_score(uji.label, y_pred, average="macro"), 4),
        "per_kelas": {LABEL_ID[k]: {m: round(rep[k][m], 4) for m in ("precision", "recall", "f1-score")} for k in labels},
        "confusion_matrix": {"label": [LABEL_ID[k] for k in labels], "nilai": cm.tolist()},
    }
    METRIK_PATH.write_text(json.dumps(metrik, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Model disimpan: {MODEL_PATH.relative_to(ROOT)} ({MODEL_PATH.stat().st_size / 1e6:.1f} MB)")
    print(f"Akurasi uji {metrik['akurasi']:.3f} | F1 makro {metrik['f1_makro']:.3f} | {time.time() - t0:.0f} detik")


if __name__ == "__main__":
    main()
