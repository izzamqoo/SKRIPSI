import mysql.connector
import pandas as pd
import streamlit as st 

# Konfigurasi Database
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="e_gudang"
    )

def reset_table(table_name):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0;") 
        cursor.execute(f"TRUNCATE TABLE {table_name}")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1;") 
        conn.commit()
        conn.close()
    except Exception as e:
        st.error(f"Gagal reset tabel {table_name}: {e}")

def save_historis(tanggal, stok):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = "INSERT INTO data_historis (tanggal, stok_mcb) VALUES (%s, %s)"
        cursor.execute(query, (tanggal, stok))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        st.error(f"Gagal simpan historis: {e}")
        return False

def get_data_historis():
    try:
        conn = get_connection()
        df = pd.read_sql("SELECT id, DATE_FORMAT(tanggal, '%Y-%m-%d') as tanggal, stok_mcb FROM data_historis ORDER BY tanggal ASC", conn)
        conn.close()
        return df
    except:
        return pd.DataFrame()

def get_data_interval():
    try:
        conn = get_connection()
        df = pd.read_sql("SELECT * FROM distribusi_interval ORDER BY interval_bawah ASC", conn)
        conn.close()
        return df
    except:
        return pd.DataFrame()

# simpan hasil
def save_hasil_simulasi(data_hasil):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Query Insert ke tabel hasil_prediksi
        query = """
            INSERT INTO hasil_prediksi 
            (iterasi, tanggal, nilai_random, hasil_prediksi, data_aktual, error_absolut, error_persen)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        
        # Siapkan data dalam bentuk list of tuples
        values = []
        for row in data_hasil:
            err_abs = row['Error Absolut']
            if err_abs == "-": err_abs = 0
            
            err_pct = row['Error %']
            if err_pct == "-": err_pct = 0
            
            values.append((
                row['Iterasi'], 
                row['Tanggal'],
                row['Nilai Random'],
                row['Hasil Prediksi'],
                row['Data Uji (Aktual)'],
                err_abs,
                err_pct
            ))
            
        # Eksekusi banyak baris sekaligus
        cursor.executemany(query, values)
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        st.error(f"Gagal menyimpan hasil simulasi: {e}")
        return False 
    
