# Proyek 2 — Kalkulator Matriks & Kriptografi Hill Cipher (Python UI)

Mini-aplikasi berbasis **Python 3** (tanpa dependensi pihak ketiga) untuk memenuhi tugas **Proyek 2 Project Based Learning — Aljabar Linier (Determinan, Aturan Cramer, dan Invers Matriks)**.

## Fitur Utama
1. **Input Matriks Dinamis + Tambah Foto (AI Vision)**:
   - Mendukung matriks persegi $2\times2$, $3\times3$, $4\times4$, hingga $5\times5$ (bilangan bulat, desimal, maupun pecahan seperti `1/2`).
   - **Scan / Upload Foto Matriks**: Unggah foto, *drag-and-drop*, atau tempel screenshot (`Ctrl+V`) untuk mengisi angka matriks dan SPL secara otomatis menggunakan AI Vision (`GEMINI_API_KEY` dikonfigurasi di server melalui `.env`).
2. **Determinan (Ekspansi Kofaktor)**: Perhitungan rekursif beserta log langkah ekspansi kofaktor baris pertama dan status *invertible/singular*.
3. **Invers Matriks**:
   - **Metode Adjoin** dengan rumus $A^{-1} = \frac{1}{\det(A)} \cdot \operatorname{adj}(A)$ lengkap dengan matriks Minor, Kofaktor, dan Adjoin.
   - **Metode Eliminasi Baris (Gauss-Jordan)** lengkap dengan langkah Operasi Baris Elementer (OBE).
   - Verifikasi otomatis $A \cdot A^{-1} = I$ dan perbandingan kedua metode.
4. **Solusi SPL (Aturan Cramer)**: Menghitung $\det(A)$, matriks pengganti $A_1, \dots, A_n$, nilai $x_i = \det(A_i)/\det(A)$, dan verifikasi substitusi $Ax = b$.
5. **Studi Kasus Nyata — Kriptografi Hill Cipher**: Enkripsi, dekripsi, analisis kunci invertible modulo 26, serta verifikasi pemulihan blok menggunakan Aturan Cramer modulo 26.

---

## Rincian Studi Kasus Nyata (Acuan Bagian B.4 Laporan)

### 1. Deskripsi Kasus: Kriptografi Klasik *Hill Cipher*
Studi kasus yang diambil pada proyek ini adalah **enkripsi dan dekripsi pesan teks menggunakan algoritma kriptografi *Hill Cipher*** (ditemukan oleh Lester S. Hill pada tahun 1929). *Hill Cipher* merupakan aplikasi langsung Aljabar Linier di bidang keamanan informasi karena seluruh proses pengamanan pesan bergantung pada:
- **Determinan Matriks** untuk memvalidasi apakah matriks kunci $K$ layak dipakai (*invertible* dalam aritmetika modulo 26).
- **Invers Matriks (Metode Adjoin)** untuk membentuk matriks kunci dekripsi $K^{-1} \bmod 26$.
- **Aturan Cramer** untuk membuktikan bahwa setiap blok *plaintext* $p$ dapat dipulihkan secara unik sebagai solusi dari Sistem Persamaan Linier modular $K \cdot p \equiv c \pmod{26}$.

Setiap huruf alfabet dipetakan ke bilangan bulat pada $\mathbb{Z}_{26}$:
`A = 0, B = 1, C = 2, ..., L = 11, ..., X = 23, Y = 24, Z = 25`.
Pesan kemudian dipecah menjadi blok-blok vektor kolom berukuran $n$ (sesuai ordo matriks kunci $n \times n$). Jika panjang pesan bukan kelipatan $n$, ditambahkan huruf *padding* `X` di akhir pesan.

### 2. Matriks Kunci & Bukti Invertible ($\det(K) \neq 0$)
Pada aplikasi disediakan dua preset studi kasus (kunci $2 \times 2$ dan $3 \times 3$). Berikut rincian lengkap **Studi Kasus Utama ($2 \times 2$)**:

**Matriks Kunci $K$:**

```math
K = \begin{bmatrix} 3 & 3 \\ 2 & 5 \end{bmatrix}
```

**Syarat Invertible di $\mathbb{R}$ dan $\mathbb{Z}_{26}$:**

1. Hitung determinan dengan ekspansi kofaktor:

```math
\det(K) = (3)(5) - (3)(2) = 15 - 6 = 9 \neq 0
```

2. Cek koprima terhadap modulo 26:

```math
\gcd(9, 26) = 1
```

Karena $\det(K) \neq 0$ dan $\gcd(\det(K), 26) = 1$, maka matriks kunci $K$ **terbukti invertible** pada $\mathbb{Z}_{26}$.

3. Cari invers modular determinan:

```math
9 \times 3 = 27 \equiv 1 \pmod{26} \implies \det(K)^{-1} \equiv 3 \pmod{26}
```

4. Hitung matriks Adjoin dan Invers Kunci $K^{-1} \bmod 26$:

```math
\operatorname{adj}(K) = \begin{bmatrix} 5 & -3 \\ -2 & 3 \end{bmatrix}
```

```math
K^{-1} \bmod 26 = 3 \cdot \begin{bmatrix} 5 & -3 \\ -2 & 3 \end{bmatrix} \bmod 26 = \begin{bmatrix} 15 & -9 \\ -6 & 9 \end{bmatrix} \bmod 26 = \begin{bmatrix} 15 & 17 \\ 20 & 9 \end{bmatrix}
```

5. **Verifikasi Identitas:**

```math
K \cdot K^{-1} \bmod 26 = \begin{bmatrix} 3 & 3 \\ 2 & 5 \end{bmatrix} \begin{bmatrix} 15 & 17 \\ 20 & 9 \end{bmatrix} \bmod 26 = \begin{bmatrix} 105 & 78 \\ 130 & 79 \end{bmatrix} \bmod 26 = \begin{bmatrix} 1 & 0 \\ 0 & 1 \end{bmatrix} = I_2
```

*Catatan:* Preset kedua untuk ordo $3 \times 3$ menggunakan kunci klasik berikut dengan $\det(K) \equiv 25 \pmod{26}$ dan $\gcd(25, 26) = 1$ untuk pesan `"INFORMATIKA"`:

```math
K_{3\times3} = \begin{bmatrix} 6 & 24 & 1 \\ 13 & 16 & 10 \\ 20 & 17 & 15 \end{bmatrix}
```

### 3. Proses Enkripsi dan Dekripsi
- **Pesan Asli (*Plaintext*):** `ALJABARLINIER` (13 huruf $\rightarrow$ ditambah padding `X` menjadi 14 huruf: **`ALJABARLINIERX`**, terbagi menjadi 7 blok berukuran 2).
- **Rumus Enkripsi:** $C = K \cdot P \bmod 26$. Contoh perhitungan **Blok 1 (`AL`)**:

```math
P_1 = \begin{bmatrix} 0 \\ 11 \end{bmatrix} \implies C_1 = \begin{bmatrix} 3 & 3 \\ 2 & 5 \end{bmatrix} \begin{bmatrix} 0 \\ 11 \end{bmatrix} \bmod 26 = \begin{bmatrix} 33 \\ 55 \end{bmatrix} \bmod 26 = \begin{bmatrix} 7 \\ 3 \end{bmatrix} \rightarrow \text{HD}
```

- **Hasil Enkripsi Keseluruhan (*Ciphertext*):** **`HDBSDCGLLDKKQT`**

| Blok | Plaintext | Vektor $P$ | Ciphertext | Vektor $C$ |
| :---: | :---: | :---: | :---: | :---: |
| 1 | `AL` | `[0, 11]` | `HD` | `[7, 3]` |
| 2 | `JA` | `[9, 0]` | `BS` | `[1, 18]` |
| 3 | `BA` | `[1, 0]` | `DC` | `[3, 2]` |
| 4 | `RL` | `[17, 11]` | `GL` | `[6, 11]` |
| 5 | `IN` | `[8, 13]` | `LD` | `[11, 3]` |
| 6 | `IE` | `[8, 4]` | `KK` | `[10, 10]` |
| 7 | `RX` | `[17, 23]` | `QT` | `[16, 19]` |

- **Rumus Dekripsi:** $P = K^{-1} \cdot C \bmod 26$. Contoh verifikasi **Blok 1 (`HD`)**:

```math
P_1 = \begin{bmatrix} 15 & 17 \\ 20 & 9 \end{bmatrix} \begin{bmatrix} 7 \\ 3 \end{bmatrix} \bmod 26 = \begin{bmatrix} 156 \\ 167 \end{bmatrix} \bmod 26 = \begin{bmatrix} 0 \\ 11 \end{bmatrix} \rightarrow \text{AL}
```

- **Hasil Dekripsi Keseluruhan:** **`ALJABARLINIERX`** (100% kembali identik dengan *plaintext* ber-padding).

### 4. Penyelesaian SPL dengan Aturan Cramer pada Hill Cipher
Proses dekripsi Blok 1 (`HD` = $[7, 3]^T$) juga dapat dipandang sebagai penyelesaian SPL modular $K \cdot p \equiv c \pmod{26}$:

```math
\begin{cases}
3p_1 + 3p_2 \equiv 7 \pmod{26} \\
2p_1 + 5p_2 \equiv 3 \pmod{26}
\end{cases}
```

Dengan **Aturan Cramer modulo 26** ($p_i \equiv \det(K_i) \cdot \det(K)^{-1} \pmod{26}$, di mana $\det(K)^{-1} \equiv 3$):

1. Ganti kolom ke-1 dengan vektor $c$:

```math
\det(K_1) = \det\begin{bmatrix} 7 & 3 \\ 3 & 5 \end{bmatrix} = 35 - 9 = 26 \implies p_1 \equiv 26 \times 3 = 78 \equiv 0 \pmod{26} \text{ (huruf A)}
```

2. Ganti kolom ke-2 dengan vektor $c$:

```math
\det(K_2) = \det\begin{bmatrix} 3 & 7 \\ 2 & 3 \end{bmatrix} = 9 - 14 = -5 \implies p_2 \equiv (-5) \times 3 = -15 \equiv 11 \pmod{26} \text{ (huruf L)}
```

Hasil Aturan Cramer menghasilkan vektor $[0, 11]$ (**`AL`**), yang **100% cocok** dengan hasil dekripsi menggunakan invers adjoin $K^{-1} \bmod 26$.

---

## Ringkasan Kasus Uji Matriks (Acuan Bagian B.3 Laporan)

| Kasus | Ukuran | Matriks Uji $A$ | Det. (Program) | Det. (Manual) | Invers / Status | Solusi SPL Cramer ($Ax=b$) | Sesuai? |
| :---: | :---: | :--- | :---: | :---: | :--- | :--- | :---: |
| 1 | $2\times2$ | `[[4, 7], [2, 6]]` | `10` | `10` | `[[3/5, -7/10], [-1/5, 2/5]]` | $b=[11, 8] \Rightarrow x=[1, 1]$ | Ya |
| 2 | $3\times3$ | `[[2, -1, 0], [-1, 2, -1], [0, -1, 2]]` | `4` | `4` | `[[3/4, 1/2, 1/4], [1/2, 1, 1/2], [1/4, 1/2, 3/4]]` | $b=[1, 0, 1] \Rightarrow x=[1, 1, 1]$ | Ya |
| 3 | $3\times3$ | `[[1, 2, 3], [4, 5, 6], [7, 8, 9]]` | `0` | `0` | Singular (ditolak dengan tepat) | Tidak ada solusi tunggal | Ya |
| 4 | $4\times4$ | `[[1,2,0,1],[0,1,2,1],[1,0,1,2],[2,1,1,0]]` | `-16` | `-16` | $A \cdot A^{-1} = I_4$ (Adjoin = Gauss-Jordan) | $b=[4,4,4,4] \Rightarrow x=[1,1,1,1]$ | Ya |

---

## Cara Menjalankan Aplikasi
Pastikan Python 3.10+ terpasang, lalu jalankan:

```powershell
git clone https://github.com/nvlhzby/Tugas-Project-ALIN.git
cd Tugas-Project-ALIN
python app.py
```

Aplikasi akan berjalan di `http://127.0.0.1:8000` dan otomatis membuka browser.

*(Opsional untuk fitur Tambah Foto AI Vision: salin `.env.example` menjadi `.env`, lalu isi `GEMINI_API_KEY` Anda dari https://aistudio.google.com/apikey).*

## Cara Menjalankan Pengujian Otomatis
```powershell
python tests/test_matrix.py
```
