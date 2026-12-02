import os
import requests

API_KEY = os.getenv("BPS_API_KEY")

if not API_KEY:
    raise ValueError("BPS_API_KEY tidak ditemukan.")

URL = "https://webapi.bps.go.id/v1/api/dataexim/"

params = {
    "sumber": 1,
    "periode": 1,
    "kodehs": "01,02,03,04,05,06,07,08,09,10,11,12,13,14,15,16,17,18,19,20",
    "jenishs": 1,
    "tahun": 2023,
    "key": API_KEY
}

try:
    response = requests.get(URL, params=params, timeout=60)

    print("HTTP STATUS:", response.status_code)
    print("URL PARAMETER:", response.url.split("?")[0])
    print("PESAN API:")
    print(response.text[:1500])

    if response.status_code == 200:
        hasil = response.json()
        print("STATUS:", hasil.get("status"))
        print("KETERSEDIAAN:", hasil.get("data-availability"))
        print("JUMLAH RECORD:", len(hasil.get("data", [])))

except requests.RequestException as e:
    print("ERROR:", str(e))