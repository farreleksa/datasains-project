"""
Mengambil judul berita ekonomi Indonesia dari Google News RSS (gratis, tanpa API key), lalu memberi
label sentimen dengan model AI di models/sentimen.joblib.

Jalankan dari folder utama repo (butuh internet):
    python scripts/ambil_berita.py              # 6 topik bawaan, berita 30 hari terakhir
    python scripts/ambil_berita.py --hari 90    # rentang lebih panjang

Keluaran:
- data/raw/berita/rss_<tanggal>.csv     data mentah (tidak diunggah ke GitHub)
- data/processed/berita_sentimen.csv  judul + label + probabilitas (dibaca build_database.py)
Yang disimpan hanya judul, sumber, tanggal, dan tautan; isi artikel tidak diambil.
"""

from __future__ import annotations

import argparse
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from eid import sentimen  # noqa: E402

TOPIK = {
    "Pertumbuhan Ekonomi": '"pertumbuhan ekonomi" indonesia',
    "Inflasi": "inflasi indonesia",
    "Ketenagakerjaan": "pengangguran OR PHK indonesia",
    "Perdagangan": '"neraca perdagangan" OR ekspor indonesia',
    "Rupiah": "rupiah dolar",
    "Suku Bunga": '"BI Rate" OR "suku bunga" bank indonesia',
}
URL = "https://news.google.com/rss/search?q={q}+when:{hari}d&hl=id&gl=ID&ceid=ID:id"
HEADERS = {"User-Agent": "Mozilla/5.0 (proyek lab sains data; edukasi)"}


def parse_rss(xml_text: str, topik: str) -> list[dict]:
    """Ubah XML RSS menjadi baris data. Judul Google News berformat 'Judul - Sumber'."""
    root = ET.fromstring(xml_text)
    rows = []
    for item in root.iter("item"):
        judul = (item.findtext("title") or "").strip()
        sumber = (item.findtext("source") or "").strip()
        if sumber and judul.endswith(f" - {sumber}"):
            judul = judul[: -len(sumber) - 3].strip()
        tgl = item.findtext("pubDate")
        try:
            tanggal = parsedate_to_datetime(tgl).astimezone(timezone.utc).strftime("%Y-%m-%d") if tgl else None
        except (TypeError, ValueError):
            tanggal = None
        if judul:
            rows.append({"topik": topik, "judul": judul, "sumber": sumber or None,
                         "tanggal": tanggal, "url": (item.findtext("link") or "").strip()})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hari", type=int, default=30, help="ambil berita N hari terakhir (default 30)")
    args = ap.parse_args()

    if not sentimen.tersedia():
        sys.exit("Model belum ada. Jalankan dulu: python scripts/latih_model_sentimen.py")

    semua: list[dict] = []
    for topik, q in TOPIK.items():
        url = URL.format(q=quote_plus(q), hari=args.hari)
        try:
            r = requests.get(url, headers=HEADERS, timeout=30)
            r.raise_for_status()
            rows = parse_rss(r.text, topik)
            semua += rows
            print(f"{topik:22s} {len(rows):4d} judul")
        except (requests.RequestException, ET.ParseError) as exc:
            print(f"{topik:22s} GAGAL: {exc}")
        time.sleep(1.5)

    if not semua:
        sys.exit("Tidak ada berita yang berhasil diambil. Periksa koneksi internet lalu coba lagi.")

    df = pd.DataFrame(semua).drop_duplicates(subset=["judul"]).reset_index(drop=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    raw_dir = ROOT / "data" / "raw" / "berita"
    raw_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(raw_dir / f"rss_{stamp}.csv", index=False, encoding="utf-8-sig")

    hasil = pd.DataFrame(sentimen.prediksi(df.judul.tolist()))
    out = pd.concat([df, hasil], axis=1)
    out["diambil_pada"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    out.to_csv(ROOT / "data" / "processed" / "berita_sentimen.csv", index=False, encoding="utf-8-sig")

    print(f"\n{len(out)} judul unik diberi label sentimen -> data/processed/berita_sentimen.csv")
    print(out.label.value_counts().to_string())
    print("\nLanjutkan dengan: python scripts/build_database.py")


if __name__ == "__main__":
    main()
