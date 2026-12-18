"""
hill_cipher.py
Studi Kasus Nyata Proyek 2: Kriptografi Sederhana menggunakan Hill Cipher.

Penerapan langsung konsep:
1. Determinan matriks (ekspansi kofaktor) untuk mengecek validitas matriks kunci K:
   - det(K) != 0 (invertible di R)
   - gcd(det(K) mod 26, 26) == 1 (invertible di Z_26)
2. Invers matriks (metode Adjoin modulo 26):
   - K^(-1) mod 26 = (det(K)^(-1) mod 26) * adj(K) mod 26
3. Enkripsi (C = K * P mod 26) dan Dekripsi (P = K^(-1) * C mod 26)
4. Demonstrasi Aturan Cramer: menyelesaikan sistem persamaan linear K * p = c
   (atau pembuktian aljabar di Z_26) untuk memulihkan vektor blok plaintext.
"""

from __future__ import annotations

import sys
from fractions import Fraction
from math import gcd
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

_BASE_DIR = Path(__file__).resolve().parent
if str(_BASE_DIR) not in sys.path:
    sys.path.insert(0, str(_BASE_DIR))

from matrix_core import (
    Matrix,
    NumberLike,
    determinant_cofactor,
    ensure_square,
    format_fraction,
    minor_and_cofactor_matrices,
    parse_matrix,
    transpose,
)

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
MOD = 26


def mod_inverse(a: int, m: int = MOD) -> int:
    """Menghitung invers modular a^(-1) mod m menggunakan Extended Euclidean Algorithm."""
    a = a % m
    if gcd(a, m) != 1:
        raise ValueError(
            f"Determinan {a} tidak memiliki invers modulo {m} karena gcd({a}, {m}) = {gcd(a, m)} ≠ 1."
        )
    # Python 3.8+ mendukung pow(a, -1, m)
    return pow(a, -1, m)


def parse_integer_key_matrix(raw_matrix: Sequence[Sequence[NumberLike]]) -> List[List[int]]:
    """Memvalidasi matriks kunci Hill Cipher sebagai matriks persegi bilangan bulat."""
    frac_matrix = parse_matrix(raw_matrix)
    n = ensure_square(frac_matrix)
    if n not in (2, 3):
        raise ValueError("Studi kasus Hill Cipher mendukung matriks kunci ukuran 2x2 atau 3x3.")
    int_matrix: List[List[int]] = []
    for row in frac_matrix:
        int_row: List[int] = []
        for val in row:
            if val.denominator != 1:
                raise ValueError(
                    f"Elemen matriks kunci Hill Cipher harus bilangan bulat (ditemukan {format_fraction(val)})."
                )
            int_row.append(val.numerator)
        int_matrix.append(int_row)
    return int_matrix


def key_matrix_analysis(raw_key: Sequence[Sequence[NumberLike]]) -> Dict[str, Any]:
    """
    Menganalisis matriks kunci K:
    - det(K) via ekspansi kofaktor
    - gcd(det(K) mod 26, 26)
    - invers modular det(K)^(-1) mod 26
    - matriks adjoin adj(K)
    - matriks kunci invers K^(-1) mod 26
    """
    key_int = parse_integer_key_matrix(raw_key)
    key_frac: Matrix = [[Fraction(v) for v in row] for row in key_int]

    det_frac, det_steps = determinant_cofactor(key_frac, record_steps=True)
    det_int = det_frac.numerator
    det_mod = det_int % MOD
    g = gcd(det_mod, MOD)

    if det_int == 0:
        raise ValueError("Matriks kunci tidak valid: det(K) = 0 (matriks singular/tidak invertible).")
    if g != 1:
        raise ValueError(
            f"Matriks kunci tidak valid untuk Hill Cipher mod 26: det(K) = {det_int} "
            f"(det mod 26 = {det_mod}), sehingga gcd({det_mod}, 26) = {g} ≠ 1. "
            "Pilih matriks dengan determinan ganjil dan bukan kelipatan 13."
        )

    det_inv_mod = mod_inverse(det_mod, MOD)
    _, cofactors = minor_and_cofactor_matrices(key_frac)
    adjoint_frac = transpose(cofactors)
    adjoint_int = [[val.numerator for val in row] for row in adjoint_frac]
    inv_key_mod = [[(det_inv_mod * val) % MOD for val in row] for row in adjoint_int]

    # Verifikasi K * K^(-1) mod 26 == I
    n = len(key_int)
    verify_product = [
        [
            sum(key_int[i][k] * inv_key_mod[k][j] for k in range(n)) % MOD
            for j in range(n)
        ]
        for i in range(n)
    ]

    return {
        "n": n,
        "key": key_int,
        "det": det_int,
        "det_mod": det_mod,
        "gcd_26": g,
        "det_inv_mod": det_inv_mod,
        "det_steps": det_steps,
        "adjoint": adjoint_int,
        "inverse_key": inv_key_mod,
        "verify_identity_mod26": verify_product,
    }


def clean_text(text: str) -> str:
    """Membersihkan teks menjadi huruf kapital A-Z saja."""
    cleaned = "".join(ch for ch in text.upper() if ch in ALPHABET)
    if not cleaned:
        raise ValueError("Pesan harus mengandung minimal satu huruf A-Z.")
    return cleaned


def text_to_blocks(text: str, block_size: int, pad_char: str = "X") -> Tuple[str, List[List[int]], int]:
    """Mengubah teks A-Z menjadi blok vektor angka (0..25) berukuran block_size."""
    cleaned = clean_text(text)
    pad_len = (-len(cleaned)) % block_size
    padded = cleaned + (pad_char * pad_len)
    blocks: List[List[int]] = []
    for i in range(0, len(padded), block_size):
        chunk = padded[i : i + block_size]
        blocks.append([ALPHABET.index(ch) for ch in chunk])
    return padded, blocks, pad_len


def blocks_to_text(blocks: Sequence[Sequence[int]]) -> str:
    """Mengubah daftar blok vektor angka (0..25) kembali menjadi string A-Z."""
    return "".join(ALPHABET[num % MOD] for block in blocks for num in block)


def mat_vec_mul_mod(matrix: Sequence[Sequence[int]], vec: Sequence[int], mod: int = MOD) -> List[int]:
    """Perkalian matriks-vektor dalam aritmetika modulo."""
    return [
        sum(matrix[i][j] * vec[j] for j in range(len(vec))) % mod
        for i in range(len(matrix))
    ]


def cramer_decrypt_block_mod26(
    key: Sequence[Sequence[int]],
    cipher_vec: Sequence[int],
    det_inv_mod: int,
) -> Dict[str, Any]:
    """
    Memulihkan 1 blok plaintext p dari sistem K * p ≡ c (mod 26) menggunakan Aturan Cramer:
    p_i ≡ det(K_i) * det(K)^(-1) (mod 26).
    """
    n = len(key)
    key_frac: Matrix = [[Fraction(v) for v in row] for row in key]
    c_frac = [Fraction(v) for v in cipher_vec]

    recovered: List[int] = []
    details: List[Dict[str, Any]] = []
    for col in range(n):
        k_i = [
            [c_frac[r] if c == col else key_frac[r][c] for c in range(n)]
            for r in range(n)
        ]
        det_i_frac, _ = determinant_cofactor(k_i, record_steps=False)
        det_i = det_i_frac.numerator
        p_i = (det_i * det_inv_mod) % MOD
        recovered.append(p_i)
        details.append(
            {
                "variable": f"p{col + 1}",
                "det_Ki": det_i,
                "value": p_i,
                "char": ALPHABET[p_i],
            }
        )
    return {
        "cipher_vec": list(cipher_vec),
        "recovered_vec": recovered,
        "recovered_text": "".join(ALPHABET[v] for v in recovered),
        "details": details,
    }


def hill_encrypt(plaintext: str, raw_key: Sequence[Sequence[NumberLike]]) -> Dict[str, Any]:
    """Enkripsi pesan menggunakan Hill Cipher dengan matriks kunci K."""
    analysis = key_matrix_analysis(raw_key)
    n = analysis["n"]
    key = analysis["key"]

    padded, p_blocks, pad_len = text_to_blocks(plaintext, n)
    c_blocks: List[List[int]] = []
    block_logs: List[Dict[str, Any]] = []

    for idx, p_vec in enumerate(p_blocks):
        c_vec = mat_vec_mul_mod(key, p_vec, MOD)
        c_blocks.append(c_vec)
        block_logs.append(
            {
                "block_index": idx + 1,
                "plain_chars": "".join(ALPHABET[v] for v in p_vec),
                "plain_vec": p_vec,
                "cipher_vec": c_vec,
                "cipher_chars": "".join(ALPHABET[v] for v in c_vec),
            }
        )

    ciphertext = blocks_to_text(c_blocks)
    return {
        "analysis": analysis,
        "original_cleaned": clean_text(plaintext),
        "padded_plaintext": padded,
        "pad_len": pad_len,
        "ciphertext": ciphertext,
        "blocks": block_logs,
    }


def hill_decrypt(ciphertext: str, raw_key: Sequence[Sequence[NumberLike]]) -> Dict[str, Any]:
    """Dekripsi ciphertext menggunakan K^(-1) mod 26 dan verifikasi blok pertama via Aturan Cramer."""
    analysis = key_matrix_analysis(raw_key)
    n = analysis["n"]
    inv_key = analysis["inverse_key"]

    cleaned = clean_text(ciphertext)
    if len(cleaned) % n != 0:
        raise ValueError(
            f"Panjang ciphertext ({len(cleaned)}) harus kelipatan ukuran matriks kunci ({n})."
        )

    _, c_blocks, _ = text_to_blocks(cleaned, n)
    p_blocks: List[List[int]] = []
    block_logs: List[Dict[str, Any]] = []

    for idx, c_vec in enumerate(c_blocks):
        p_vec = mat_vec_mul_mod(inv_key, c_vec, MOD)
        p_blocks.append(p_vec)
        block_logs.append(
            {
                "block_index": idx + 1,
                "cipher_chars": "".join(ALPHABET[v] for v in c_vec),
                "cipher_vec": c_vec,
                "plain_vec": p_vec,
                "plain_chars": "".join(ALPHABET[v] for v in p_vec),
            }
        )

    plaintext = blocks_to_text(p_blocks)
    cramer_demo = cramer_decrypt_block_mod26(
        analysis["key"], c_blocks[0], analysis["det_inv_mod"]
    )

    return {
        "analysis": analysis,
        "ciphertext": cleaned,
        "plaintext": plaintext,
        "blocks": block_logs,
        "cramer_block1_verification": cramer_demo,
    }
