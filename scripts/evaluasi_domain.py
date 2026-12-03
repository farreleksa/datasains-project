"""
Validasi model pada domain berita ekonomi dengan label manual dari tim.

Langkah:
1. python scripts/evaluasi_domain.py --buat-sampel 100
   -> membuat data/processed/label_manual_berita.csv berisi 100 judul acak, kolom label_manual masih kosong.
2. Isi kolom label_manual dengan Positif / Netral / Negatif (minimal dua anggota tim, lalu sepakati).
   Pedoman: Positif = nada optimis atau kabar baik; Negatif = nada kritis, masalah, atau penurunan
   yang merugikan; Netral = informatif tanpa kecenderungan.
3. python scripts/evaluasi_domain.py
   -> menghitung akurasi & F1 model terhadap label manual -> models/metrik_domain_berita.json
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from eid.sentimen import DOMAIN_PATH, URUTAN, prediksi  # noqa: E402

BERITA = ROOT / "data" / "processed" / "berita_sentimen.csv"
LABEL = ROOT / "data" / "processed" / "label_manual_berita.csv"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--buat-sampel", type=int, metavar="N")
    args = ap.parse_args()

    if args.buat_sampel:
        if not BERITA.exists():
            sys.exit("data/processed/berita_sentimen.csv belum ada. Jalankan dulu scripts/ambil_berita.py")
        if LABEL.exists():
            sys.exit(f"{LABEL.name} sudah ada; hapus atau ganti namanya dulu agar label yang sudah diisi tidak tertimpa.")
        b = pd.read_csv(BERITA, encoding="utf-8-sig")
        s = b.sample(min(args.buat_sampel, len(b)), random_state=42)[["topik", "judul"]]
        s["label_manual"] = ""
        s.to_csv(LABEL, index=False, encoding="utf-8-sig")
        print(f"Templat dibuat: {LABEL.relative_to(ROOT)} ({len(s)} judul). Isi kolom label_manual.")
        return

    if not LABEL.exists():
        sys.exit("Belum ada label manual. Jalankan: python scripts/evaluasi_domain.py --buat-sampel 100")
    d = pd.read_csv(LABEL, encoding="utf-8-sig")
    d["label_manual"] = d["label_manual"].astype(str).str.strip().str.capitalize()
    d = d[d.label_manual.isin(URUTAN)]
    if len(d) < 30:
        sys.exit(f"Baru {len(d)} judul berlabel valid. Isi minimal 30 agar evaluasi bermakna.")

    pred = [p["label"] for p in prediksi(d.judul.tolist())]
    hasil = {
        "dievaluasi_pada": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "jumlah": int(len(d)),
        "akurasi": round(accuracy_score(d.label_manual, pred), 4),
        "f1_makro": round(f1_score(d.label_manual, pred, average="macro", labels=URUTAN, zero_division=0), 4),
        "confusion_matrix": {"label": URUTAN, "nilai": confusion_matrix(d.label_manual, pred, labels=URUTAN).tolist()},
    }
    DOMAIN_PATH.write_text(json.dumps(hasil, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Akurasi pada berita ekonomi: {hasil['akurasi']:.3f} | F1 makro {hasil['f1_makro']:.3f} (n={len(d)})")


if __name__ == "__main__":
    main()
