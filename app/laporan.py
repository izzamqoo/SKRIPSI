from fpdf import FPDF
from datetime import date
import pandas as pd

LOGO_FILENAME = "logo E-Gantung (2).png" 

class PDF(FPDF):
    def header(self): 
        try:
            self.image(LOGO_FILENAME, 10, 8, 25) 
        except:
            pass
        
        self.set_font('Arial', 'B', 16)
        self.cell(0, 10, 'PLN UP3 GRESIK', 0, 1, 'C')
        self.set_font('Arial', 'B', 12)
        self.cell(0, 10, 'LAPORAN PREDIKSI KEBUTUHAN MCB', 0, 1, 'C')
        self.set_font('Arial', 'I', 10)
        self.cell(0, 6, 'Metode: Probabilistic Monte Carlo Simulation', 0, 1, 'C')
        self.line(10, 35, 200, 35)
        self.ln(10)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Halaman {self.page_no()} - Dicetak oleh Sistem E-Gudang', 0, 0, 'C')

def generate_pdf_report(data_hasil, future_item, mape_score, akurasi_score, kategori, percobaan_ke):
    pdf = PDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    
    # Tanggal Cetak
    pdf.set_font('Arial', '', 9)
    pdf.cell(0, 5, f'Tanggal Cetak: {date.today().strftime("%d %B %Y")}', 0, 1, 'R')
    pdf.ln(5)

    # --- BAGIAN 1: HASIL PREDIKSI MASA DEPAN (HIGHLIGHT) ---
    if future_item:
        # Judul Seksi
        pdf.set_font('Arial', 'B', 12)
        pdf.cell(0, 8, 'A. HASIL PREDIKSI PERIODE BERIKUTNYA', 0, 1, 'L')
        
        # Buat Kotak Kuning (Highlight)
        pdf.set_fill_color(255, 250, 205) # Warna LemonChiffon (Kuning Muda)
        pdf.set_draw_color(255, 165, 0)   # Garis Orange
        pdf.rect(10, pdf.get_y(), 190, 40, 'DF') # Draw & Fill
        
        # Masuk ke dalam kotak
        current_y = pdf.get_y()
        pdf.set_y(current_y + 5)
        
        # Bulan Target
        tgl_target = pd.to_datetime(future_item['Tanggal']).strftime("%B %Y")
        pdf.set_font('Arial', 'B', 11)
        pdf.set_text_color(100, 100, 100) # Abu tua
        pdf.cell(0, 6, f'TARGET PREDIKSI: {tgl_target.upper()}', 0, 1, 'C')
        
        # Angka Besar (Stok)
        pdf.set_font('Arial', 'B', 24)
        pdf.set_text_color(0, 0, 0) # Hitam
        pdf.cell(0, 12, f"{future_item['Hasil Prediksi']} Pcs", 0, 1, 'C')
        
        # Detail Kecil (Random Number)
        pdf.set_font('Arial', '', 10)
        pdf.set_text_color(200, 50, 50) # Merah bata
        pdf.cell(0, 6, f"(Generated Random Number: {future_item['Nilai Random']})", 0, 1, 'C')
        
        # Balikkan warna ke hitam untuk teks selanjutnya
        pdf.set_text_color(0, 0, 0)
        pdf.ln(15) 
    
    else:
        # Jika tidak ada prediksi masa depan (user cuma validasi masa lalu)
        pdf.ln(5)

    # --- BAGIAN 2: EVALUASI PERFORMA ---
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 8, 'B. EVALUASI AKURASI SISTEM (DATA HISTORIS)', 0, 1, 'L')
    
    # Kotak Info Biru Muda
    pdf.set_fill_color(230, 240, 255) # Biru sangat muda
    pdf.set_draw_color(0, 0, 0)       # Garis Hitam biasa
    pdf.rect(10, pdf.get_y(), 190, 30, 'DF')
    
    pdf.set_xy(15, pdf.get_y() + 5)
    pdf.set_font('Arial', '', 11)
    
    # Kolom Kiri
    pdf.cell(90, 6, f'Tingkat Error (MAPE): {mape_score:.2f}%', 0, 0)
    # Kolom Kanan
    pdf.cell(90, 6, f'Kategori Akurasi: {kategori}', 0, 1)
    
    pdf.set_x(15)
    pdf.font_style = 'B'
    pdf.cell(90, 6, f'Tingkat Akurasi: {akurasi_score:.2f}%', 0, 0)
    
    pdf.font_style = 'I'
    pdf.set_font('Arial', 'I', 9)
    pdf.cell(90, 6, f'(*Ditemukan pada Iterasi ke-{percobaan_ke})', 0, 1)
    
    pdf.ln(15)

    # --- BAGIAN 3: TABEL DETAIL ---
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 8, 'C. TABEL DETAIL VALIDASI & SIMULASI', 0, 1, 'L')
    
    # Header Tabel
    pdf.set_font('Arial', 'B', 9)
    pdf.set_fill_color(200, 200, 200) # Abu-abu header
    col_w = [15, 35, 25, 30, 30, 30, 25] 
    headers = ['No', 'Tanggal', 'Random', 'Prediksi', 'Aktual', 'Error Abs', 'Error %']
    
    for i in range(len(headers)):
        pdf.cell(col_w[i], 8, headers[i], 1, 0, 'C', True)
    pdf.ln()
    
    # Isi Tabel
    pdf.set_font('Arial', '', 9)
    for i, row in enumerate(data_hasil):
        # Format Tanggal
        tgl_str = pd.to_datetime(row['Tanggal']).strftime('%d-%m-%Y')
        
        pdf.cell(col_w[0], 8, str(i + 1), 1, 0, 'C')
        pdf.cell(col_w[1], 8, tgl_str, 1, 0, 'C')
        pdf.cell(col_w[2], 8, str(row['Nilai Random']), 1, 0, 'C')
        pdf.cell(col_w[3], 8, str(row['Hasil Prediksi']), 1, 0, 'C')
        pdf.cell(col_w[4], 8, str(row['Data Uji (Aktual)']), 1, 0, 'C')
        pdf.cell(col_w[5], 8, str(row['Error Absolut']), 1, 0, 'C')
        
        err_pct = row.get('Error %', '-')
        if isinstance(err_pct, (int, float)):
             err_pct = f"{err_pct:.1f}%"
        pdf.cell(col_w[6], 8, str(err_pct), 1, 0, 'C')
        pdf.ln()

    return pdf.output(dest='S').encode('latin-1')