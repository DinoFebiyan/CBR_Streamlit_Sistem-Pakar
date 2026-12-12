import os
import streamlit as st
from function import hitung_weighted_jaccard

KUNCI_PAKAR = "pakar123"


def baca_csv_baris(nama_file):
    if not os.path.exists(nama_file):
        return []
    hasil = []
    with open(nama_file, "r") as f:
        for baris in f:
            bersih = baris.replace("\n", "").replace('"', "")
            if bersih != "":
                hasil = hasil + [bersih]
    return hasil


def baca_vektor(nama_file):
    if not os.path.exists(nama_file):
        return []
    hasil = []
    with open(nama_file, "r") as f:
        for baris in f:
            if "," in baris:
                angka = [float(x) for x in baris.replace("\n", "").split(",")]
                hasil = hasil + [angka]
    return hasil


def tulis_baris_aman(nama_file, teks):
    with open(nama_file, "a+") as f:
        f.seek(0)
        isi = f.read()
        if isi != "" and not isi.endswith("\n"):
            f.write("\n")
        f.write(teks + "\n")


def simpan_kasus_baru(nama_penyakit, vektor_gejala):
    penyakit_simpan = '"' + nama_penyakit + '"' if "," in nama_penyakit else nama_penyakit
    tulis_baris_aman("dataPenyakit.csv", penyakit_simpan)

    teks_vektor = ",".join("0" if x == 0 else str(x) for x in vektor_gejala)
    tulis_baris_aman("vektorPenyakit.csv", teks_vektor)


def cek_duplikat_kasus(df_penyakit, df_vektor, nama_penyakit, vektor_baru):
    for i in range(len(df_penyakit)):
        if df_penyakit[i] == nama_penyakit:
            sama = True
            for j in range(len(vektor_baru)):
                if round(float(df_vektor[i][j]), 2) != round(float(vektor_baru[j]), 2):
                    sama = False
                    break
            if sama:
                return True
    return False


def baca_kasus_pending():
    if not os.path.exists("kasusPending.csv"):
        return []
    daftar = []
    with open("kasusPending.csv", "r") as f:
        for baris in f:
            bersih = baris.strip()
            if "|" in bersih:
                bagian = bersih.split("|")
                if len(bagian) == 3:
                    penyakit_awal = bagian[0].replace('"', "")
                    skor_awal = float(bagian[1])
                    vektor_biner = [int(x) for x in bagian[2].split(",")]
                    daftar.append({
                        "penyakit_awal": penyakit_awal,
                        "skor_awal": skor_awal,
                        "vektor": vektor_biner,
                    })
    return daftar


def tulis_semua_kasus_pending(daftar):
    with open("kasusPending.csv", "w") as f:
        for item in daftar:
            p_simpan = '"' + item["penyakit_awal"] + '"' if "," in item["penyakit_awal"] else item["penyakit_awal"]
            v_str = ",".join(str(x) for x in item["vektor"])
            f.write(f"{p_simpan}|{item['skor_awal']:.4f}|{v_str}\n")


def simpan_kasus_ke_pending(penyakit_awal, skor_awal, vektor_biner):
    daftar = baca_kasus_pending()
    for item in daftar:
        if item["vektor"] == vektor_biner:
            return False
    p_simpan = '"' + penyakit_awal + '"' if "," in penyakit_awal else penyakit_awal
    v_str = ",".join(str(x) for x in vektor_biner)
    tulis_baris_aman("kasusPending.csv", f"{p_simpan}|{skor_awal:.4f}|{v_str}")
    return True


def main_page():
    df_gejala = baca_csv_baris("dataGejala.csv")
    df_penyakit = baca_csv_baris("dataPenyakit.csv")
    df_vektor = baca_vektor("vektorPenyakit.csv")

    if "hasil_cbr" not in st.session_state:
        st.session_state.hasil_cbr = None

    st.html("""
        <h1 style="text-align: center; color: #FF7A00; margin-bottom: 0.5rem;">
            Orange Checker
        </h1>
    """)

    col_kiri, col_kanan = st.columns([1.7, 1])

    with col_kiri:
        st.subheader("Sistem Pakar Diagnosa Penyakit Tanaman Jeruk")
        st.write(
            "Pilih gejala yang anda lihat pada tanaman jeruk anda, kemudian klik tombol "
            "'Proses Diagnosa' untuk mendapatkan hasil diagnosa penyakit."
        )

    with col_kanan:
        st.image("jeruk.png")

    st.divider()
    st.markdown("#### Pilih Gejala yang Terlihat")
    kasusBaru = []

    for idx, gejala in enumerate(df_gejala):
        pilih = st.checkbox(gejala, key=f"gejala_cb_{idx}")
        kasusBaru = kasusBaru + [1] if pilih else kasusBaru + [0]

    with st.expander("Menemukan gejala baru yang belum ada di daftar? Usulkan ke Pakar"):
        with st.form("form_usulan_gejala_petani", clear_on_submit=True):
            usulan_nama = st.text_input("Deskripsikan gejala baru yang ditemukan pada tanaman jeruk:")
            kirim_usulan = st.form_submit_button("Kirim Usulan Gejala")
            if kirim_usulan:
                if usulan_nama.strip() == "":
                    st.error("Deskripsi gejala tidak boleh kosong.")
                else:
                    gejala_clean = usulan_nama.strip().replace('"', "")
                    if gejala_clean in df_gejala:
                        st.info("Gejala tersebut sudah ada di daftar pilihan di atas.")
                    else:
                        tulis_baris_aman("usulanGejala.csv", gejala_clean)
                        st.success("Usulan gejala telah dikirim dan menunggu persetujuan pakar.")

    if st.button("Proses Diagnosa", type="primary", key="btn_proses_diagnosa"):
        hasil_akhir = []
        for i in range(len(df_penyakit)):
            nilai = hitung_weighted_jaccard(df_vektor[i], kasusBaru)
            hasil_akhir = hasil_akhir + [nilai]

        daftar_kandidat = []
        for i in range(len(df_penyakit)):
            if hasil_akhir[i] > 0:
                daftar_kandidat.append({
                    "index": i,
                    "penyakit": df_penyakit[i],
                    "skor": hasil_akhir[i],
                })

        daftar_kandidat.sort(key=lambda item: item["skor"], reverse=True)

        if len(daftar_kandidat) == 0:
            st.session_state.hasil_cbr = None
            st.warning("Tidak ada penyakit yang terdiagnosa. Silakan pilih gejala!")
        else:
            kasus_terbaik = daftar_kandidat[0]
            masuk_antrean = False
            if kasus_terbaik["skor"] < 0.80:
                masuk_antrean = simpan_kasus_ke_pending(
                    kasus_terbaik["penyakit"], kasus_terbaik["skor"], kasusBaru
                )

            st.session_state.hasil_cbr = {
                "penyakit_reuse": kasus_terbaik["penyakit"],
                "skor_terbesar": kasus_terbaik["skor"],
                "semua_skor": hasil_akhir,
                "masuk_antrean": masuk_antrean,
            }

    if st.session_state.hasil_cbr is not None:
        data_cbr = st.session_state.hasil_cbr
        st.markdown("#### Hasil Diagnosa")
        st.success(f"Diagnosis: **{data_cbr['penyakit_reuse']}**")
        st.write(f"Nilai Kemiripan Penyakit: **{data_cbr['skor_terbesar']:.4f}**")

        if data_cbr["skor_terbesar"] < 0.80:
            st.warning(
                "Nilai kemiripan penyakit tanaman anda kecil, sehingga hasil diagnosa mungkin kurang akurat. "
                "Data kombinasi gejala ini telah dikirim ke antrean tinjauan pakar."
            )

        st.markdown("#### Kecenderungan Kemiripan Kasus Lainnya")
        skor_penyakit_lain = {}
        for i in range(len(df_penyakit)):
            nama_p = df_penyakit[i]
            skor_i = data_cbr["semua_skor"][i]
            if nama_p != data_cbr["penyakit_reuse"] and skor_i > 0:
                if nama_p not in skor_penyakit_lain or skor_i > skor_penyakit_lain[nama_p]:
                    skor_penyakit_lain[nama_p] = skor_i

        if len(skor_penyakit_lain) == 0:
            st.write("Tidak ada penyakit lain yang mirip dengan gejala yang dipilih.")
        else:
            for nama_p, skor_max in sorted(skor_penyakit_lain.items(), key=lambda x: x[1], reverse=True):
                st.write(f"{nama_p} : {skor_max:.4f}")

    st.divider()
    col_info, col_btn_pakar = st.columns([2, 1])
    with col_info:
        st.caption("Akses khusus pakar untuk validasi kasus baru, persetujuan gejala, dan pengelolaan basis kasus.")
    with col_btn_pakar:
        if st.button("Login Pakar", key="btn_masuk_pakar", use_container_width=True):
            st.session_state.page = "pakar"
            st.rerun()

    st.divider()
    st.html("""
        <div style="text-align: center; font-size: 0.85rem; padding: 5px 0; color: #4B5563;">
            ©<strong>OrangeChecker</strong> <br> Sistem Pakar Diagnosa Penyakit Tanaman Jeruk<br>
            Dikembangkan oleh: <br> <strong>Dino Febiyan (362458302043)</strong> | 3D-Teknologi Rekayasa Perangkat Lunak | SPK<br>
            <strong><a href="https://ojs.trigunadharma.ac.id/index.php/jsi/article/download/8463/3141" target="_blank" style="color: #FF7A00; text-decoration: none;">Artikel Penelitian</a></strong>
        </div>
    """)


def pakar_page():
    if "akses_pakar" not in st.session_state:
        st.session_state.akses_pakar = False

    if not st.session_state.akses_pakar:
        st.title("Login Pakar")
        st.info("Masukkan kunci pakar untuk meninjau kasus baru, menyetujui usulan gejala, dan mengelola basis kasus.")
        st.info("demo: pakar123")

        input_kunci = st.text_input("Masukkan Kunci Pakar", type="password", key="input_kunci_panel_pakar")
        col_login, col_back = st.columns(2)
        with col_login:
            if st.button("Masuk", type="primary", key="btn_login_pakar", use_container_width=True):
                if input_kunci == KUNCI_PAKAR:
                    st.session_state.akses_pakar = True
                    st.rerun()
                else:
                    st.error("Kunci salah!")
        with col_back:
            if st.button("Kembali ke Beranda", key="btn_back_login_pakar", use_container_width=True):
                st.session_state.page = "main"
                st.rerun()
        return

    df_gejala = baca_csv_baris("dataGejala.csv")
    df_penyakit = baca_csv_baris("dataPenyakit.csv")
    df_vektor = baca_vektor("vektorPenyakit.csv")
    daftar_unik_penyakit = list(dict.fromkeys(df_penyakit))

    col_title, col_logout = st.columns([3, 1])
    with col_title:
        st.title("Panel Kendali Pakar")
    with col_logout:
        if st.button("Kunci & Keluar", key="btn_logout_pakar", use_container_width=True):
            st.session_state.akses_pakar = False
            st.session_state.page = "main"
            st.rerun()

    tab1, tab2, tab3, tab4 = st.tabs([
        "Validasi Kasus Baru",
        "Persetujuan Gejala",
        "Tambah Penyakit Baru",
        "Edit / Hapus Basis Kasus",
    ])

    # TAB 1: VALIDASI KASUS BARU
    with tab1:
        st.subheader("Antrean Kasus dengan Kemiripan Rendah")
        st.caption(
            "Tinjau kombinasi gejala yang dikirim pengguna. Jika valid, tetapkan diagnosis dan bobot lalu simpan ke basis kasus. "
            "Jika input tidak valid, tolak agar tidak masuk ke basis data."
        )

        antrean_kasus = baca_kasus_pending()
        if len(antrean_kasus) == 0:
            st.success("Tidak ada antrean kasus baru yang menunggu validasi.")
        else:
            opsi_kasus = [
                f"Antrean {idx + 1} - Dugaan: {k['penyakit_awal']} (Skor: {k['skor_awal']:.4f})"
                for idx, k in enumerate(antrean_kasus)
            ]
            pilih_idx = st.selectbox(
                "Pilih Kasus yang Akan Ditinjau:",
                range(len(antrean_kasus)),
                format_func=lambda i: opsi_kasus[i],
                key="select_antrean_kasus",
            )
            kasus_aktif = antrean_kasus[pilih_idx]

            st.write("**Gejala yang dipilih pengguna:**")
            vektor_kasus = kasus_aktif["vektor"]
            while len(vektor_kasus) < len(df_gejala):
                vektor_kasus.append(0)

            for i in range(len(df_gejala)):
                if vektor_kasus[i] == 1:
                    st.write(f"- {df_gejala[i]}")

            default_p_idx = (
                daftar_unik_penyakit.index(kasus_aktif["penyakit_awal"])
                if kasus_aktif["penyakit_awal"] in daftar_unik_penyakit
                else 0
            )
            diagnosis_terpilih = st.selectbox(
                "Tetapkan Diagnosis Penyakit:",
                daftar_unik_penyakit,
                index=default_p_idx,
                key=f"revise_diag_tab1_{pilih_idx}",
            )

            st.write("**Tentukan Bobot Gejala Aktif untuk Disimpan:**")
            vektor_simpan = []
            for i in range(len(df_gejala)):
                if vektor_kasus[i] == 1:
                    b_val = st.slider(
                        f"Bobot: {df_gejala[i]}",
                        0.1,
                        1.0,
                        0.7,
                        0.01,
                        key=f"slider_retain_tab1_{pilih_idx}_{i}",
                    )
                    vektor_simpan.append(b_val)
                else:
                    vektor_simpan.append(0.0)

            col_simpan_r, col_tolak_r = st.columns(2)
            with col_simpan_r:
                if st.button("Simpan ke Basis Kasus", type="primary", key="btn_approve_kasus", use_container_width=True):
                    if cek_duplikat_kasus(df_penyakit, df_vektor, diagnosis_terpilih, vektor_simpan):
                        st.warning("Kasus identik sudah ada di basis data. Antrean dibersihkan.")
                    else:
                        simpan_kasus_baru(diagnosis_terpilih, vektor_simpan)
                        st.success(f"Kasus valid disimpan sebagai '{diagnosis_terpilih}'.")
                    antrean_kasus.pop(pilih_idx)
                    tulis_semua_kasus_pending(antrean_kasus)
                    st.rerun()

            with col_tolak_r:
                if st.button("Tolak / Abaikan", key="btn_reject_kasus", use_container_width=True):
                    antrean_kasus.pop(pilih_idx)
                    tulis_semua_kasus_pending(antrean_kasus)
                    st.info("Kasus ditolak dan dihapus dari antrean.")
                    st.rerun()

    # TAB 2: PERSETUJUAN USULAN GEJALA
    with tab2:
        st.subheader("Usulan Gejala Baru dari Pengguna")
        usulan_list = baca_csv_baris("usulanGejala.csv")

        if len(usulan_list) == 0:
            st.info("Belum ada usulan gejala baru.")
        else:
            idx_usulan = st.selectbox(
                "Pilih Usulan Gejala:",
                range(len(usulan_list)),
                format_func=lambda i: f"Usulan {i + 1}: {usulan_list[i]}",
                key="select_usulan_gejala",
            )
            teks_gejala_edit = st.text_input(
                "Sempurnakan Redaksi Nama Gejala:",
                value=usulan_list[idx_usulan],
                key=f"edit_nama_usulan_{idx_usulan}",
            )

            st.write("Pilih Penyakit yang Memiliki Gejala Ini (bisa lebih dari satu):")
            penyakit_terpilih_list = []
            for p_idx, nama_p in enumerate(daftar_unik_penyakit):
                if st.checkbox(nama_p, key=f"cb_penyakit_usulan_{idx_usulan}_{p_idx}"):
                    penyakit_terpilih_list.append(nama_p)

            bobot_gejala_baru = st.slider(
                "Tentukan Bobot Gejala:",
                0.1,
                1.0,
                0.5,
                0.01,
                key=f"bobot_usulan_{idx_usulan}",
            )

            col_acc, col_dec = st.columns(2)
            with col_acc:
                if st.button("Setujui & Tambahkan ke Sistem", type="primary", key="btn_acc_gejala", use_container_width=True):
                    if teks_gejala_edit.strip() == "":
                        st.error("Nama gejala tidak boleh kosong.")
                    elif len(penyakit_terpilih_list) == 0:
                        st.error("Pilih minimal satu penyakit yang terkait dengan gejala ini.")
                    else:
                        g_final = '"' + teks_gejala_edit.strip() + '"' if "," in teks_gejala_edit else teks_gejala_edit.strip()
                        tulis_baris_aman("dataGejala.csv", g_final)

                        vektor_matrix = []
                        with open("vektorPenyakit.csv", "r") as csvVektor:
                            for baris in csvVektor:
                                if "," in baris:
                                    vektor_matrix.append(baris.replace("\n", "").split(","))

                        for i in range(len(df_penyakit)):
                            dataBaru = str(bobot_gejala_baru) if df_penyakit[i] in penyakit_terpilih_list else "0"
                            vektor_matrix[i].append(dataBaru)

                        with open("vektorPenyakit.csv", "w") as csvVektor:
                            for baris in vektor_matrix:
                                csvVektor.write(",".join(str(x) for x in baris) + "\n")

                        usulan_list.pop(idx_usulan)
                        with open("usulanGejala.csv", "w") as f:
                            for u in usulan_list:
                                f.write(u + "\n")

                        st.success("Gejala baru disetujui dan ditambahkan ke basis kasus.")
                        st.rerun()

            with col_dec:
                if st.button("Tolak Usulan Gejala", key="btn_dec_gejala", use_container_width=True):
                    usulan_list.pop(idx_usulan)
                    with open("usulanGejala.csv", "w") as f:
                        for u in usulan_list:
                            f.write(u + "\n")
                    st.info("Usulan gejala ditolak.")
                    st.rerun()

    # TAB 3: TAMBAH PENYAKIT BARU
    with tab3:
        st.subheader("Tambah Penyakit Baru ke Basis Pengetahuan")
        with st.form("form_tambah_penyakit_tab3"):
            nama_penyakit = st.text_input("Nama Penyakit Baru")
            st.write("Tentukan bobot setiap gejala (biarkan 0 jika tidak terkait):")

            daftar_bobot = []
            for i in range(len(df_gejala)):
                bobot = st.slider(df_gejala[i], 0.0, 1.0, 0.0, 0.01, key=f"tp_slider_{i}")
                daftar_bobot.append(bobot)

            submitted = st.form_submit_button("Simpan Penyakit Baru", type="primary")
            if submitted:
                if nama_penyakit.strip() == "":
                    st.error("Nama penyakit tidak boleh kosong!")
                elif not any(b > 0 for b in daftar_bobot):
                    st.error("Minimal satu gejala harus memiliki bobot lebih dari 0!")
                else:
                    simpan_kasus_baru(nama_penyakit.strip(), daftar_bobot)
                    st.success(f"Penyakit baru '{nama_penyakit.strip()}' berhasil ditambahkan.")
                    st.rerun()

    # TAB 4: EDIT / HAPUS BASIS KASUS
    with tab4:
        st.subheader("Edit atau Hapus Kasus Penyakit")
        if len(df_penyakit) == 0:
            st.warning("Belum ada data penyakit.")
        else:
            opsi_edit = [f"Baris {i + 1}: {df_penyakit[i]}" for i in range(len(df_penyakit))]
            index_pilih = st.selectbox(
                "Pilih Baris Kasus Penyakit:",
                range(len(df_penyakit)),
                format_func=lambda i: opsi_edit[i],
                key="pilih_edit_penyakit_tab4",
            )

            penyakit_terpilih = st.text_input(
                "Nama Penyakit",
                value=df_penyakit[index_pilih],
                key=f"nama_penyakit_tab4_{index_pilih}",
            )
            st.write("Sesuaikan bobot gejala untuk kasus ini:")

            bobot_revisi = []
            for i in range(len(df_gejala)):
                nilai_awal = df_vektor[index_pilih][i]
                b = st.slider(
                    df_gejala[i],
                    0.0,
                    1.0,
                    float(nilai_awal),
                    0.01,
                    key=f"slider_edit_tab4_{index_pilih}_{i}",
                )
                bobot_revisi.append(b)

            col_simpan, col_hapus = st.columns(2)
            with col_simpan:
                if st.button("Simpan Perubahan", type="primary", key="btn_simpan_edit_tab4", use_container_width=True):
                    if penyakit_terpilih.strip() == "":
                        st.error("Nama penyakit tidak boleh kosong!")
                    elif not any(b > 0 for b in bobot_revisi):
                        st.error("Minimal satu gejala harus memiliki bobot lebih dari 0!")
                    else:
                        df_penyakit[index_pilih] = penyakit_terpilih.strip()
                        df_vektor[index_pilih] = bobot_revisi

                        with open("dataPenyakit.csv", "w") as f:
                            for p in df_penyakit:
                                p_final = '"' + p + '"' if "," in p else p
                                f.write(p_final + "\n")

                        with open("vektorPenyakit.csv", "w") as f:
                            for baris in df_vektor:
                                v_str = ",".join("0" if x == 0 else str(x) for x in baris)
                                f.write(v_str + "\n")

                        st.success("Perubahan berhasil disimpan.")
                        st.rerun()

            with col_hapus:
                if st.button("Hapus Baris Kasus Ini", key="btn_hapus_edit_tab4", use_container_width=True):
                    if len(df_penyakit) <= 1:
                        st.error("Minimal harus tersisa 1 kasus penyakit di sistem!")
                    else:
                        with open("dataPenyakit.csv", "w") as f:
                            for i in range(len(df_penyakit)):
                                if i != index_pilih:
                                    p_final = '"' + df_penyakit[i] + '"' if "," in df_penyakit[i] else df_penyakit[i]
                                    f.write(p_final + "\n")

                        with open("vektorPenyakit.csv", "w") as f:
                            for i in range(len(df_vektor)):
                                if i != index_pilih:
                                    v_str = ",".join("0" if x == 0 else str(x) for x in df_vektor[i])
                                    f.write(v_str + "\n")
                        st.rerun()