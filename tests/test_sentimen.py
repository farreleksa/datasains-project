"""Uji model AI sentimen dan pengurai RSS. Teks di sini adalah fixture uji, bukan data berita."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eid import sentimen  # noqa: E402

pytestmark = pytest.mark.skipif(not sentimen.tersedia(), reason="model belum dilatih")

RSS_FIXTURE = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>
<item><title>Judul uji pertama - Sumber Uji</title><link>https://contoh.invalid/a</link>
<pubDate>Mon, 01 Dec 2025 03:00:00 GMT</pubDate><source url="https://contoh.invalid">Sumber Uji</source></item>
<item><title>Judul uji kedua tanpa sumber</title><link>https://contoh.invalid/b</link><pubDate>tanggal-rusak</pubDate></item>
</channel></rss>"""


def test_prediksi_label_dan_probabilitas_valid():
    hasil = sentimen.prediksi(["kalimat uji satu", "kalimat uji dua"])
    assert len(hasil) == 2
    for h in hasil:
        assert h["label"] in sentimen.URUTAN
        total = sum(h[k] for k in sentimen.URUTAN)
        assert abs(total - 1) < 1e-6
        assert h["keyakinan"] == max(h[k] for k in sentimen.URUTAN)


def test_metrik_tersimpan_dan_wajar():
    m = sentimen.metrik()
    assert m["jumlah_uji"] == 500
    assert 0.6 <= m["akurasi"] <= 1.0
    assert set(m["per_kelas"]) == set(sentimen.URUTAN)


def test_bersihkan_teks():
    assert sentimen.bersihkan("Cek https://x.id  INFLASI!!") == "cek inflasi"


def test_parse_rss_memotong_sumber_dan_tanggal_rusak():
    from ambil_berita import parse_rss
    rows = parse_rss(RSS_FIXTURE, "Uji")
    assert rows[0]["judul"] == "Judul uji pertama"
    assert rows[0]["sumber"] == "Sumber Uji"
    assert rows[0]["tanggal"] == "2025-12-01"
    assert rows[1]["tanggal"] is None
