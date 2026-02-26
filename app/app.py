import streamlit as st
import pandas as pd
from datetime import date
import time
import io  
import database as db
import logika as lg
import laporan as lp

# Halaman & css
st.set_page_config(
    page_title="E-Gudang | Prediksi MCB",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600;700&display=swap');
    html, body, [class*="css"]  { font-family: 'Poppins', sans-serif; }
    
    .stRadio > label { font-weight: 600; color: #0e4e8e; }
    
    /* Box Kuning */
    .future-box {
        background-color: #fff9c4; 
        border: 2px solid #fbc02d;
        border-radius: 10px;
        padding: 20px;
        text-align: center;
        margin-bottom: 20px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .future-title { color: #f57f17; font-weight: 700; margin-bottom: 10px; font-size: 1.1rem; }
    .future-val { color: #333; font-size: 2.5rem; font-weight: 800; margin-bottom: 5px; }
    .future-rnd { color: #d84315; font-weight: 600; font-size: 1rem; margin-bottom: 5px; }
    .future-sub { color: #666; font-size: 0.85rem; }
    
    /* Box Biru */
    .acc-box {
        background-color: #e3f2fd;
        border: 2px solid #2196f3;
        border-radius: 10px;
        padding: 15px;
        margin-bottom: 20px;
    }
</style>
""", unsafe_allow_html=True)

LOGO_FILENAME = "logo E-Gantung (2).png"

# Navigasi
PAGES = ["Dashboard", "Data Historis", "Analisis Interval", "Simulasi Prediksi"]

if "current_page" not in st.session_state:
    st.session_state["current_page"] = PAGES[0]

def on_radio_change():
    st.session_state["current_page"] = st.session_state.nav_radio_key

with st.sidebar:
    try:
        st.image(LOGO_FILENAME, use_container_width=True)
    except:
        st.header("⚡ E-Gudang")
    
    st.markdown("---")
    st.subheader("Menu Utama")
    st.radio(
        "Pilih Halaman:",
        PAGES,
        index=PAGES.index(st.session_state["current_page"]),
        key="nav_radio_key",
        on_change=on_radio_change,
        label_visibility="collapsed"
    )
    st.markdown("---")
    st.caption("© 2025 E-Gudang PLN UP3 Gresik")

selected_page = st.session_state["current_page"]

# Halaman Dasboard
if selected_page == "Dashboard":
    st.title("Dashboard Utama")
    st.markdown("Selamat datang di Sistem Prediksi Kebutuhan MCB Gudang PLN UP3 Gresik.")

    conn = db.get_connection()
    df_last = pd.read_sql("SELECT * FROM data_historis ORDER BY tanggal DESC LIMIT 1", conn)
    conn.close()
    
    col1, col2 = st.columns(2)
    with col1:
        last_stock = df_last.iloc[0]['stok_mcb'] if not df_last.empty else "-"
        st.metric("📦 Data Stok Terakhir", f"{last_stock} Pcs")
    with col2:
        mape_show = st.session_state.get('mape_terbaik', 100)
        acc_text = f"{100-mape_show:.2f}%" if mape_show != 100 else "-"
        st.metric("🎯 Akurasi Prediksi Terakhir", acc_text)
    
    st.divider()
    st.markdown("### Panduan & Alur Sistem")
    
    c_info1, c_info2 = st.columns(2)
    with c_info1:
        st.info("**Tata Cara Penggunaan:**")
        st.markdown("""
        1.  **Data Historis:** Input data penjualan masa lalu.
        2.  **Analisis Interval:** Hitung probabilitas.
        3.  **Simulasi Prediksi:** * Upload Data Uji.
            * Isi Stok '0' untuk bulan yang akan diprediksi.
            * Klik 'Jalankan Simulasi'.
        """)
    with c_info2:
        st.warning("**Logika Monte Carlo (Optimasi Iterasi):**")
        st.markdown("""
        1.  Hitung Distribusi & Interval.
        2.  Sistem melakukan **Looping (Iterasi)** otomatis hingga 1000x.
        3.  Setiap iterasi dihitung error-nya (MAPE).
        4.  Sistem memilih iterasi dengan **MAPE Terkecil**.
        5.  Hasil terbaik ditampilkan sebagai prediksi akhir.
        """)

# Halaman Gistoris
elif selected_page == "Data Historis":
    st.title("Data Historis MCB")
    
    tab1, tab2 = st.tabs(["Tabel Data", "Tambah / Import Data"])

    with tab1:
        conn = db.get_connection()
        df = pd.read_sql("SELECT id, DATE_FORMAT(tanggal, '%Y-%m-%d') as tanggal, stok_mcb FROM data_historis ORDER BY tanggal ASC", conn)
        conn.close()

        if not df.empty:
            col_m1, col_m2 = st.columns(2)
            col_m1.metric("Total Data", f"{len(df)} Bulan")
            col_m2.metric("Total Stok", f"{df['stok_mcb'].sum():,} Pcs")
            
            st.dataframe(df, use_container_width=True, hide_index=True)
            
            c1, c2 = st.columns([1, 3])
            with c1:
                if st.button("Hapus Semua"):
                    db.reset_table("data_historis"); db.reset_table("distribusi_interval"); st.rerun()
            with c2:
                if st.button("Proses Hitung Distribusi", type="primary", use_container_width=True):
                    with st.spinner("Menghitung statistik..."):
                        time.sleep(1)
                        status, msg = lg.hitung_distribusi_otomatis()
                        if status: 
                            st.success("Selesai! Lanjut ke Analisis Interval."); time.sleep(1)
                            st.session_state["current_page"] = "Analisis Interval"; st.rerun()
                        else: st.error(msg)
        else:
            st.warning("Data kosong.")

    with tab2:
        st.subheader("Input Data Baru")
        metode = st.radio("Pilih Metode Input:", ["Upload Excel", "Input Manual"], horizontal=True)
        st.markdown("---")

        if metode == "Upload Excel":
            col_upl, col_tmpl = st.columns([3, 1])
            with col_tmpl:
                df_template = pd.DataFrame({
                    "tanggal": ["2024-01-01", "2024-02-01"],
                    "stok": [300, 320]
                })
                buffer = io.BytesIO()
                with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
                    df_template.to_excel(writer, index=False)
                
                st.download_button(
                    label="Download Template",
                    data=buffer.getvalue(),
                    file_name="Template_Data_Historis.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    help="Klik untuk download contoh format Excel"
                )

            with col_upl:
                st.caption("Format Excel: Kolom 'tanggal' (YYYY-MM-DD) dan 'stok' (Angka).")
                file_up = st.file_uploader("Pilih File Excel", type=['xlsx'])
                if file_up and st.button("Import Data Excel", type="primary"):
                    try:
                        d = pd.read_excel(file_up); d.columns = map(str.lower, d.columns)
                        for _, r in d.iterrows(): db.save_historis(pd.to_datetime(r['tanggal']).date(), int(r['stok']))
                        st.success("Sukses Import Excel!"); time.sleep(0.5); st.rerun()
                    except Exception as e: st.error(str(e))
        
        elif metode == "Input Manual":
            st.caption("Masukkan data transaksi per bulan secara manual.")
            with st.form("form_manual"):
                col_in1, col_in2 = st.columns(2)
                with col_in1:
                    tgl_manual = st.date_input("Tanggal Pencatatan")
                with col_in2:
                    stok_manual = st.number_input("Jumlah Stok (Pcs)", min_value=1, step=1)
                
                if st.form_submit_button("Simpan Data Manual", type="primary"):
                    try:
                        db.save_historis(tgl_manual, stok_manual)
                        st.success(f"Data tanggal {tgl_manual} berhasil disimpan!"); time.sleep(1); st.rerun()
                    except Exception as e: st.error(f"Gagal menyimpan: {e}")

# Halaman Analisis
elif selected_page == "Analisis Interval":
    st.title(" Analisis Distribusi")
    conn = db.get_connection()
    df_int = pd.read_sql("SELECT stok_mcb, probabilitas, kumulatif, interval_bawah, interval_atas FROM distribusi_interval ORDER BY interval_bawah ASC", conn)
    conn.close()
    
    if not df_int.empty:
        df_show = df_int.copy()
        df_show.columns = ['Stok (Unit)', 'Probabilitas', 'Kumulatif', 'Interval Bawah', 'Interval Atas']
        for col in ['Stok (Unit)', 'Interval Bawah', 'Interval Atas']:
            df_show[col] = df_show[col].astype(int)
        
        st.dataframe(df_show.style.format({'Probabilitas': '{:.4f}', 'Kumulatif': '{:.4f}'}), use_container_width=True, height=500)
    else:
        st.warning("Belum ada data distribusi.")

# Halaman Hasil
elif selected_page == "Simulasi Prediksi":
    st.title(" Simulasi Prediksi Monte Carlo")
    
    df_ref = db.get_data_interval()
    
    if df_ref.empty:
        st.error("Data Interval Kosong. Harap hitung distribusi dulu.")
    else:
        col_input, col_result = st.columns([1, 2], gap="large")
        
        # Input
        with col_input:
            st.subheader("1. Data Uji")
            st.caption("Upload Excel (Isi Stok 0 untuk bulan prediksi).")
            
            subtab1, subtab2 = st.tabs(["Upload Excel", "Manual"])
            
            with subtab1:
                df_template_uji = pd.DataFrame({
                    "tanggal": ["2025-01-01", "2025-02-01", "2025-03-01"],
                    "stok": [410, 390, 0] 
                })
                buf_uji = io.BytesIO()
                with pd.ExcelWriter(buf_uji, engine='xlsxwriter') as w:
                    df_template_uji.to_excel(w, index=False)
                
                st.download_button(
                    label="📥 Download Template Data Uji",
                    data=buf_uji.getvalue(),
                    file_name="Template_Data_Uji.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                    help="Gunakan template ini. Isi stok '0' untuk bulan yang ingin diprediksi."
                )
                st.markdown("---")

                file_uji = st.file_uploader("File Excel", type=['xlsx'], label_visibility="collapsed")
                if file_uji:
                    try:
                        df_u = pd.read_excel(file_uji); df_u.columns = map(str.lower, df_u.columns)
                        st.session_state['data_uji_hybrid'] = [
                            {'tanggal': str(pd.to_datetime(r['tanggal']).date()), 'aktual': int(r['stok'])} 
                            for _, r in df_u.iterrows()
                        ]
                        st.success(f"Terbaca: {len(st.session_state['data_uji_hybrid'])} Baris")
                    except Exception as e: st.error(f"Error: {e}")

            with subtab2:
                with st.form("add_man"):
                    t = st.date_input("Bulan")
                    s = st.number_input("Stok (0 utk Prediksi)", min_value=0)
                    if st.form_submit_button("Tambah"):
                        if 'data_uji_hybrid' not in st.session_state: st.session_state['data_uji_hybrid'] = []
                        st.session_state['data_uji_hybrid'].append({'tanggal': str(t), 'aktual': s})
                        st.success("Ditambahkan")
            
            if 'data_uji_hybrid' in st.session_state and st.session_state['data_uji_hybrid']:
                st.markdown("**Preview:**")
                st.dataframe(pd.DataFrame(st.session_state['data_uji_hybrid']), height=200)
                if st.button("Reset Data"): 
                    st.session_state['data_uji_hybrid'] = []; st.rerun()

        # Proses
        with col_result:
            st.subheader("2. Proses & Hasil")
            
            if st.button("JALANKAN SIMULASI (OPTIMASI)", type="primary", use_container_width=True):
                data_uji = st.session_state.get('data_uji_hybrid', [])
                if not data_uji:
                    st.warning("Data Uji Kosong!")
                else:
                    with st.spinner("Mencari iterasi dengan error terkecil..."):
                        time.sleep(1.0)
                        
                        all_res, best_mape, best_acc, best_att, log_history = lg.jalankan_simulasi_auto(
                            data_uji, df_ref, target_mape=10.0
                        )
                        st.session_state['mape_terbaik'] = best_mape

                        future_res = [r for r in all_res if r['Data Uji (Aktual)'] == 0]
                        past_res = [r for r in all_res if r['Data Uji (Aktual)'] > 0]
                        
                        # Prediksi
                        if future_res:
                            for item in future_res:
                                tgl_lbl = pd.to_datetime(item['Tanggal']).strftime("%B %Y")
                                st.markdown(f"""
                                <div class="future-box">
                                    <div class="future-title">PREDIKSI {tgl_lbl}</div>
                                    <div class="future-val">{item['Hasil Prediksi']} Pcs</div>
                                    <div class="future-rnd">Nilai Random: {item['Nilai Random']}</div>
                                    <div class="future-sub">Hasil dari Iterasi Terbaik (Iterasi ke-{best_att})</div>
                                </div>
                                """, unsafe_allow_html=True)
                        
                        # validasi
                        if past_res:
                            st.markdown(f"""
                            <div class="acc-box">
                                <b>✅ Optimasi Selesai!</b><br>
                                Sistem memilih <b>Iterasi ke-{best_att}</b> sebagai hasil paling akurat.
                            </div>
                            """, unsafe_allow_html=True)
                            
                            c1, c2, c3 = st.columns(3)
                            c1.metric("MAPE Terkecil", f"{best_mape:.2f}%")
                            c2.metric("Akurasi Tertinggi", f"{best_acc:.2f}%")
                            c3.metric("Iterasi Pemenang", f"#{best_att}")

                            # iterasi
                            st.markdown("---")
                            with st.expander(" Lihat Riwayat Semua Iterasi (Log Sistem)"):
                                df_log = pd.DataFrame(log_history)
                                def highlight_winner(row):
                                    if "TERBAIK" in row['Status']: return ['background-color: #d4edda; color: green; font-weight: bold'] * len(row)
                                    return [''] * len(row)
                                st.dataframe(df_log.style.apply(highlight_winner, axis=1), use_container_width=True, height=300)
                            
                            st.subheader("Detail Tabel (Iterasi Terbaik)")
                            st.dataframe(pd.DataFrame(past_res), use_container_width=True)
                            
                            st.markdown("---")
                            c_btn1, c_btn2 = st.columns([1, 2])
                            
                            with c_btn1:
                                if st.button("Simpan Hasil"):
                                    db.save_hasil_simulasi([r for r in all_res if r['Iterasi'] == best_att])
                                    st.toast("Disimpan!", icon="✅")
                            
                            with c_btn2:
                                kat_prediksi = "Buruk"
                                if best_mape < 10: kat_prediksi = "Sangat Baik"
                                elif best_mape < 20: kat_prediksi = "Baik"
                                elif best_mape < 50: kat_prediksi = "Cukup"
                                
                                future_item = future_res[0] if future_res else None
                                
                                pdf_bytes = lp.generate_pdf_report(past_res, future_item, best_mape, best_acc, kat_prediksi, best_att)
                                
                                output_excel = io.BytesIO()
                                with pd.ExcelWriter(output_excel, engine='xlsxwriter') as writer:
                                    pd.DataFrame(all_res).to_excel(writer, index=False, sheet_name='Hasil Terbaik')
                                    pd.DataFrame(log_history).to_excel(writer, index=False, sheet_name='Log Iterasi')
                                excel_data = output_excel.getvalue()

                                st.download_button("📄 Download PDF", pdf_bytes, "Laporan_MCB.pdf", "application/pdf", type="primary", use_container_width=True)
                                st.download_button("📥 Download Excel", excel_data, "Data_MCB.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)