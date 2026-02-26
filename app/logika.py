import pandas as pd
import random
from database import get_connection, reset_table

# Distribusi
def hitung_distribusi_otomatis():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM data_historis ORDER BY tanggal ASC", conn)
    
    if df.empty:
        conn.close()
        return False, "Data Historis Kosong!"

    # Hitung Frekuensi
    df_group = df.groupby('stok_mcb').size().reset_index(name='frekuensi')
    total_data_points = int(df_group['frekuensi'].sum())
    
    reset_table("distribusi_interval")
    cursor = conn.cursor()

    kumulatif_running = 0.0
    interval_bawah_next = 1 
    
    for index, row in df_group.iterrows():
        stok = int(row['stok_mcb'])
        freq = int(row['frekuensi'])
        
        prob = freq / total_data_points
        kumulatif_running += prob
        
        limit_atas_raw = round(kumulatif_running * 100)
        
        if limit_atas_raw < interval_bawah_next: limit_atas_raw = interval_bawah_next
        if limit_atas_raw > 100: limit_atas_raw = 100
            
        interval_atas = int(limit_atas_raw)
        interval_bawah = int(interval_bawah_next)
        
        query = """
            INSERT INTO distribusi_interval 
            (id_historis, stok_mcb, probabilitas, kumulatif, interval_bawah, interval_atas)
            VALUES (0, %s, %s, %s, %s, %s)
        """
        cursor.execute(query, (stok, prob, float(kumulatif_running), interval_bawah, interval_atas))
        interval_bawah_next = interval_atas + 1

    conn.commit()
    conn.close()
    return True, "Perhitungan Distribusi Selesai!"


# Hotung interval
def cari_posisi_interval(nilai_random, df_interval):
    for index, row in df_interval.iterrows():
        bawah = int(row['interval_bawah'])
        atas = int(row['interval_atas'])
        if bawah <= nilai_random <= atas:
            return int(row['stok_mcb'])
    return 0

# fungsi simulasi
def jalankan_simulasi_auto(data_uji, df_ref, max_trials=1000, target_mape=20.0, progress_callback=None):
    
    best_mape = 1000 
    best_attempt_id = 0
    best_history_data = []
    
    # siman iterasi
    summary_log = [] 
    
    for attempt in range(1, max_trials + 1):
        
        if progress_callback and attempt % 10 == 0:
            progress_callback(attempt, max_trials)

        temp_err_tot = 0
        valid_count = 0
        current_iter_data = []
        
        for i, row_uji in enumerate(data_uji):
            rnd = random.randint(1, 100)
            pred = cari_posisi_interval(rnd, df_ref)
            act = int(row_uji['aktual']) 
            
            err_abs = 0
            err_pct = 0
            
            if act > 0:
                err_abs = abs(pred - act)
                err_pct = (err_abs / act * 100)
                temp_err_tot += err_pct
                valid_count += 1
            
            current_iter_data.append({
                "Iterasi": attempt,
                "Bulan Ke": i + 1,
                "Tanggal": row_uji['tanggal'],
                "Nilai Random": rnd,
                "Hasil Prediksi": pred,
                "Data Uji (Aktual)": act, 
                "Error Absolut": err_abs,
                "Error %": err_pct
            })
        
        # Hitung Rata-rata MAPE iterasi
        if valid_count > 0:
            current_mape = temp_err_tot / valid_count
        else:
            current_mape = 0 
        
        current_acc = 100 - current_mape
        if current_acc < 0: current_acc = 0

        # [BARU] Catat hasil iterasi 
        summary_log.append({
            "Iterasi Ke": attempt,
            "MAPE (%)": round(current_mape, 2),
            "Akurasi (%)": round(current_acc, 2),
            "Status": "Simpan" 
        })

        # Cek apakah Iterasi ini lebih baik 
        if current_mape < best_mape:
            best_mape = current_mape
            best_attempt_id = attempt
            best_history_data = current_iter_data
            
            # Update status di log terakhir jadi "TERBAIK"
            summary_log[-1]["Status"] = "🏆 TERBAIK SEJAUH INI"
        
        # Stop jika sudah memenuhi target
        if best_mape <= target_mape and valid_count > 0:
            break
            
    best_akurasi = 100 - best_mape
    if best_akurasi < 0: best_akurasi = 0
            
    # Return 
    return best_history_data, best_mape, best_akurasi, best_attempt_id, summary_log