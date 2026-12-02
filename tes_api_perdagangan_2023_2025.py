import os
import requests

API_KEY = os.getenv("BPS_API_KEY")

if not API_KEY:
    raise ValueError("BPS_API_KEY tidak ditemukan.")

URL = "https://webapi.bps.go.id/v1/api/dataexim/"

for tahun in [2023, 2024, 2025]:
    print("\n" + "=" * 50)
    print("TES DATA EKSPOR HS 01 TAHUN", tahun)

    params = {
        "sumber": 1,
        "periode": 1,
        "kodehs": "01",
        "jenishs": 1,
        "tahun": tahun,
        "key": API_KEY
    }

    try:
        response = requests.get(
            URL,
            params=params,
            timeout=60
        )

        print("HTTP STATUS:", response.status_code)

        response.raise_for_status()
        hasil = response.json()

        print("STATUS API:", hasil.get("status"))
        print("KETERSEDIAAN:", hasil.get("data-availability"))
        print("JUMLAH RECORD:", len(hasil.get("data", [])))

        if hasil.get("data"):
            print("CONTOH DATA:")
            print(hasil["data"][0])

    except Exception as e:
        print("ERROR:", e)