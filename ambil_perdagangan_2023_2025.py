
def ambil_data(sumber, tahun, kode_hs):

    params = {
        "sumber": sumber,
        "periode": 1,
        "kodehs": kode_hs,
        "jenishs": 1,
        "tahun": tahun,
        "key": API_KEY
    }

    for percobaan in range(6):
        try:
            response = session.get(
                URL,
                params=params,
                timeout=90
            )

            if response.status_code == 429:
                waktu_tunggu = 30 * (percobaan + 1)

                print(
                    f"  API membatasi permintaan. "
                    f"Tunggu {waktu_tunggu} detik."
                )

                time.sleep(5)
                continue

            response.raise_for_status()
            hasil = response.json()

            return hasil

        except requests.exceptions.RequestException as e:
            waktu_tunggu = 15 * (percobaan + 1)

            print(
                f"  Percobaan {percobaan + 1} gagal: {e}"
            )

            time.sleep(waktu_tunggu)

    print(
        f"  GAGAL: {nama_sumber if 'nama_sumber' in globals() else sumber}, "
        f"{tahun}, HS {kode_hs}"
    )

    return None