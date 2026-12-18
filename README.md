# Proyek 2 — Kalkulator Matriks & Kriptografi Hill Cipher (Python UI)

Mini-aplikasi berbasis **Python 3** (tanpa dependensi pihak ketiga) untuk memenuhi tugas **Proyek 2 Project Based Learning — Aljabar Linier (Determinan, Aturan Cramer, dan Invers Matriks)**.

## Fitur Utama
1. **Input Matriks Dinamis + Tambah Foto (OCR/AI Vision)**:
   - Mendukung matriks persegi $2\times2$, $3\times3$, $4\times4$, hingga $5\times5$ (bilangan bulat, desimal, maupun pecahan seperti `1/2`).
   - **Scan / Upload Foto Matriks**: Unggah foto, *drag-and-drop*, atau tempel screenshot (`Ctrl+V`) untuk mengisi angka matriks dan SPL secara otomatis tanpa mengetik satu per satu. Mendukung **OCR Otomatis Gratis** (Tesseract.js + *preprocessing* kontras di browser) maupun **Gemini Vision API** (opsional untuk tulisan tangan).
2. **Determinan (Ekspansi Kofaktor)**: Perhitungan rekursif beserta log langkah ekspansi kofaktor baris pertama dan status *invertible/singular*.
3. **Invers Matriks**:
   - **Metode Adjoin** ($A^{-1} = \frac{1}{\det(A)}\operatorname{adj}(A)$) lengkap dengan matriks Minor, Kofaktor, dan Adjoin.
   - **Metode Eliminasi Baris (Gauss-Jordan)** lengkap dengan langkah Operasi Baris Elementer (OBE).
   - Verifikasi otomatis $A \cdot A^{-1} = I$ dan perbandingan kedua metode.
4. **Solusi SPL (Aturan Cramer)**: Menghitung $\det(A)$, matriks pengganti $A_1, \dots, A_n$, nilai $x_i = \det(A_i)/\det(A)$, dan verifikasi substitusi $Ax = b$.
5. **Studi Kasus Nyata — Kriptografi Hill Cipher**:
   - Validasi matriks kunci ($\det(K) \neq 0$ dan $\gcd(\det(K), 26) = 1$).
   - Perhitungan $K^{-1} \bmod 26$ menggunakan metode Adjoin modulo 26.
   - Enkripsi, dekripsi, tabel rincian per blok, serta verifikasi pemulihan Blok 1 menggunakan **Aturan Cramer modulo 26**.

## Cara Menjalankan Aplikasi
Pastikan Python 3.10+ terpasang, lalu jalankan:

```powershell
cd C:\Users\X1C\.gemini\antigravity\scratch\proyek2-kalkulator-matriks
python app.py
```

Aplikasi akan berjalan di `http://127.0.0.1:8000` dan otomatis membuka browser.

## Cara Menjalankan Pengujian Otomatis
```powershell
python tests/test_matrix.py
```
