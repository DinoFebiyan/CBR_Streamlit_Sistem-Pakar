import os
import json
import psycopg2
import streamlit as st
from function import hitung_weighted_jaccard

KUNCI_PAKAR = "pakar123"


def get_connection():
    db_url = st.secrets.get("DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not db_url:
        st.error("DATABASE_URL belum diatur di .streamlit/secrets.toml atau Environment Variables.")
        st.stop()
    return psycopg2.connect(db_url)


def init_db_dan_migrasi():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS gejala (
            id SERIAL PRIMARY KEY,
            nama TEXT NOT NULL
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS kasus_penyakit (
            id SERIAL PRIMARY KEY,
            nama_penyakit TEXT NOT NULL,
            vektor JSONB NOT NULL
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS kasus_pending (
            id SERIAL PRIMARY KEY,
            penyakit_awal TEXT NOT NULL,
            skor_awal DOUBLE PRECISION NOT NULL,
            vektor JSONB NOT NULL
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS usulan_gejala (
            id SERIAL PRIMARY KEY,
            nama TEXT NOT NULL
        );
    """)

    cur.execute("SELECT COUNT(*) FROM gejala;")
    jumlah_gejala = cur.fetchone()[0]

    if jumlah_gejala == 0 and os.path.exists("dataGejala.csv"):
        with open("dataGejala.csv", "r") as f:
            for baris in f:
                bersih = baris.replace("\n", "").replace('"', "").strip()
                if bersih != "":
                    cur.execute("INSERT INTO gejala (nama) VALUES (%s);", (bersih,))

    cur.execute("SELECT COUNT(*) FROM kasus_penyakit;")
    jumlah_kasus = cur.fetchone()[0]

    if jumlah_kasus == 0 and os.path.exists("dataPenyakit.csv") and os.path.exists("vektorPenyakit.csv"):
        daftar_p = []
        with open("dataPenyakit.csv", "r") as f:
            for baris in f:
                bersih = baris.replace("\n", "").replace('"', "").strip()
                if bersih != "":
                    daftar_p.append(bersih)

        daftar_v = []
        with open("vektorPenyakit.csv", "r") as f:
            for baris in f:
                if "," in baris:
                    angka = [float(x) for x in baris.replace("\n", "").split(",")]
                    daftar_v.append(angka)

        for i in range(min(len(daftar_p), len(daftar_v))):
            cur.execute(
                "INSERT INTO kasus_penyakit (nama_penyakit, vektor) VALUES (%s, %s);",
                (daftar_p[i], json.dumps(daftar_v[i])),
            )

    conn.commit()
    cur.close()
    conn.close()


def ambil_semua_gejala():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, nama FROM gejala ORDER BY id ASC;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [{"id": r[0], "nama": r[1]} for r in rows]


def ambil_semua_kasus():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, nama_penyakit, vektor FROM kasus_penyakit ORDER BY id ASC;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    hasil = []
    for r in rows:
        vektor = r[2] if isinstance(r[2], list) else json.loads(r[2])
        hasil.append({"id": r[0], "nama_penyakit": r[1], "vektor": [float(x) for x in vektor]})
    return hasil


def simpan_kasus_baru(nama_penyakit, vektor_gejala):
    conn = get_connection()
    cur = conn.cursor()
    vektor_bersih = [0.0 if x == 0 else round(float(x), 2) for x in vektor_gejala]
    cur.execute(
        "INSERT INTO kasus_penyakit (nama_penyakit, vektor) VALUES (%s, %s);",
        (nama_penyakit, json.dumps(vektor_bersih)),
    )
    conn.commit()
    cur.close()
    conn.close()


def cek_duplikat_kasus(daftar_kasus, nama_penyakit, vektor_baru):
    for item in daftar_kasus:
        if item["nama_penyakit"] == nama_penyakit:
            sama = True
            for j in range(len(vektor_baru)):
                if round(float(item["vektor"][j]), 2) != round(float(vektor_baru[j]), 2):
                    sama = False
                    break
            if sama:
                return True
    return False


def ambil_kasus_pending():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, penyakit_awal, skor_awal, vektor FROM kasus_pending ORDER BY id ASC;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    hasil = []
    for r in rows:
        vektor = r[3] if isinstance(r[3], list) else json.loads(r[3])
        hasil.append({
            "id": r[0],
            "penyakit_awal": r[1],
            "skor_awal": float(r[2]),
            "vektor": [int(x) for x in vektor],
        })
    return hasil


def simpan_kasus_ke_pending(penyakit_awal, skor_awal, vektor_biner):
    daftar = ambil_kasus_pending()
    for item in daftar:
        if item["vektor"] == vektor_biner:
            return False
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO kasus_pending (penyakit_awal, skor_awal, vektor) VALUES (%s, %s, %s);",
        (penyakit_awal, round(float(skor_awal), 4), json.dumps(vektor_biner)),
    )
    conn.commit()
    cur.close()
    conn.close()
    return True


def hapus_kasus_pending(id_pending):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM kasus_pending WHERE id = %s;", (id_pending,))
    conn.commit()
    cur.close()
    conn.close()


def ambil_usulan_gejala():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, nama FROM usulan_gejala ORDER BY id ASC;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [{"id": r[0], "nama": r[1]} for r in rows]


def tambah_usulan_gejala(nama_gejala):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO usulan_gejala (nama) VALUES (%s);", (nama_gejala,))
    conn.commit()
    cur.close()
    conn.close()


def hapus_usulan_gejala(id_usulan):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM usulan_gejala WHERE id = %s;", (id_usulan,))
    conn.commit()
    cur.close()
    conn.close()


def main_page():
    if "db_initialized" not in st.session_state:
        init_db_dan_migrasi()
        st.session_state.db_initialized = True

    data_gejala = ambil_semua_gejala()
    data_kasus = ambil_semua_kasus()

    df_gejala = [g["nama"] for g in data_gejala]
    df_penyakit = [k["nama_penyakit"] for k in data_kasus]
    df_vektor = [k["vektor"] for k in data_kasus]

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
                        tambah_usulan_gejala(gejala_clean)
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
    if "db_initialized" not in st.session_state:
        init_db_dan_migrasi()
        st.session_state.db_initialized = True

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

    data_gejala = ambil_semua_gejala()
    data_kasus = ambil_semua_kasus()

    df_gejala = [g["nama"] for g in data_gejala]
    df_penyakit = [k["nama_penyakit"] for k in data_kasus]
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

    with tab1:
        st.subheader("Antrean Kasus dengan Kemiripan Rendah")
        st.caption(
            "Tinjau kombinasi gejala yang dikirim pengguna. Jika valid, tetapkan diagnosis dan bobot lalu simpan ke basis kasus. "
            "Jika input tidak valid, tolak agar tidak masuk ke basis data."
        )

        antrean_kasus = ambil_kasus_pending()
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
                key=f"revise_diag_tab1_{kasus_aktif['id']}",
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
                        key=f"slider_retain_tab1_{kasus_aktif['id']}_{i}",
                    )
                    vektor_simpan.append(b_val)
                else:
                    vektor_simpan.append(0.0)

            col_simpan_r, col_tolak_r = st.columns(2)
            with col_simpan_r:
                if st.button("Simpan ke Basis Kasus", type="primary", key="btn_approve_kasus", use_container_width=True):
                    if cek_duplikat_kasus(data_kasus, diagnosis_terpilih, vektor_simpan):
                        st.warning("Kasus identik sudah ada di basis data. Antrean dibersihkan.")
                    else:
                        simpan_kasus_baru(diagnosis_terpilih, vektor_simpan)
                        st.success(f"Kasus valid disimpan sebagai '{diagnosis_terpilih}'.")
                    hapus_kasus_pending(kasus_aktif["id"])
                    st.rerun()

            with col_tolak_r:
                if st.button("Tolak / Abaikan", key="btn_reject_kasus", use_container_width=True):
                    hapus_kasus_pending(kasus_aktif["id"])
                    st.info("Kasus ditolak dan dihapus dari antrean.")
                    st.rerun()

    with tab2:
        st.subheader("Usulan Gejala Baru dari Pengguna")
        usulan_list = ambil_usulan_gejala()

        if len(usulan_list) == 0:
            st.info("Belum ada usulan gejala baru.")
        else:
            idx_usulan = st.selectbox(
                "Pilih Usulan Gejala:",
                range(len(usulan_list)),
                format_func=lambda i: f"Usulan {i + 1}: {usulan_list[i]['nama']}",
                key="select_usulan_gejala",
            )
            usulan_aktif = usulan_list[idx_usulan]

            teks_gejala_edit = st.text_input(
                "Sempurnakan Redaksi Nama Gejala:",
                value=usulan_aktif["nama"],
                key=f"edit_nama_usulan_{usulan_aktif['id']}",
            )

            st.write("Pilih Penyakit yang Memiliki Gejala Ini (bisa lebih dari satu):")
            penyakit_terpilih_list = []
            for p_idx, nama_p in enumerate(daftar_unik_penyakit):
                if st.checkbox(nama_p, key=f"cb_penyakit_usulan_{usulan_aktif['id']}_{p_idx}"):
                    penyakit_terpilih_list.append(nama_p)

            bobot_gejala_baru = st.slider(
                "Tentukan Bobot Gejala:",
                0.1,
                1.0,
                0.5,
                0.01,
                key=f"bobot_usulan_{usulan_aktif['id']}",
            )

            col_acc, col_dec = st.columns(2)
            with col_acc:
                if st.button("Setujui & Tambahkan ke Sistem", type="primary", key="btn_acc_gejala", use_container_width=True):
                    if teks_gejala_edit.strip() == "":
                        st.error("Nama gejala tidak boleh kosong.")
                    elif len(penyakit_terpilih_list) == 0:
                        st.error("Pilih minimal satu penyakit yang terkait dengan gejala ini.")
                    else:
                        conn = get_connection()
                        cur = conn.cursor()

                        cur.execute("INSERT INTO gejala (nama) VALUES (%s);", (teks_gejala_edit.strip(),))

                        for item in data_kasus:
                            nilai_tambahan = round(float(bobot_gejala_baru), 2) if item["nama_penyakit"] in penyakit_terpilih_list else 0.0
                            vektor_update = item["vektor"] + [nilai_tambahan]
                            cur.execute(
                                "UPDATE kasus_penyakit SET vektor = %s WHERE id = %s;",
                                (json.dumps(vektor_update), item["id"]),
                            )

                        cur.execute("DELETE FROM usulan_gejala WHERE id = %s;", (usulan_aktif["id"],))

                        conn.commit()
                        cur.close()
                        conn.close()

                        st.success("Gejala baru disetujui dan ditambahkan ke basis kasus.")
                        st.rerun()

            with col_dec:
                if st.button("Tolak Usulan Gejala", key="btn_dec_gejala", use_container_width=True):
                    hapus_usulan_gejala(usulan_aktif["id"])
                    st.info("Usulan gejala ditolak.")
                    st.rerun()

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

    with tab4:
        st.subheader("Edit atau Hapus Kasus Penyakit")
        if len(data_kasus) == 0:
            st.warning("Belum ada data penyakit.")
        else:
            opsi_edit = [f"Baris {i + 1}: {data_kasus[i]['nama_penyakit']}" for i in range(len(data_kasus))]
            index_pilih = st.selectbox(
                "Pilih Baris Kasus Penyakit:",
                range(len(data_kasus)),
                format_func=lambda i: opsi_edit[i],
                key="pilih_edit_penyakit_tab4",
            )
            kasus_edit = data_kasus[index_pilih]

            penyakit_terpilih = st.text_input(
                "Nama Penyakit",
                value=kasus_edit["nama_penyakit"],
                key=f"nama_penyakit_tab4_{kasus_edit['id']}",
            )
            st.write("Sesuaikan bobot gejala untuk kasus ini:")

            bobot_revisi = []
            for i in range(len(df_gejala)):
                nilai_awal = kasus_edit["vektor"][i]
                b = st.slider(
                    df_gejala[i],
                    0.0,
                    1.0,
                    float(nilai_awal),
                    0.01,
                    key=f"slider_edit_tab4_{kasus_edit['id']}_{i}",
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
                        vektor_bersih = [0.0 if x == 0 else round(float(x), 2) for x in bobot_revisi]
                        conn = get_connection()
                        cur = conn.cursor()
                        cur.execute(
                            "UPDATE kasus_penyakit SET nama_penyakit = %s, vektor = %s WHERE id = %s;",
                            (penyakit_terpilih.strip(), json.dumps(vektor_bersih), kasus_edit["id"]),
                        )
                        conn.commit()
                        cur.close()
                        conn.close()

                        st.success("Perubahan berhasil disimpan.")
                        st.rerun()

            with col_hapus:
                if st.button("Hapus Baris Kasus Ini", key="btn_hapus_edit_tab4", use_container_width=True):
                    if len(data_kasus) <= 1:
                        st.error("Minimal harus tersisa 1 kasus penyakit di sistem!")
                    else:
                        conn = get_connection()
                        cur = conn.cursor()
                        cur.execute("DELETE FROM kasus_penyakit WHERE id = %s;", (kasus_edit["id"],))
                        conn.commit()
                        cur.close()
                        conn.close()
                        st.rerun()