"""
ocr_parser.py
Modul parsing hasil OCR teks gambar dan ekstraksi AI Vision (opsional)
untuk mengisi matriks secara otomatis dari foto.

Fitur:
- Pembersihan artefak OCR (kurung matriks, minus Unicode, spasi setelah minus,
  serta koreksi salah baca huruf-ke-angka seperti O->0, l/I->1).
- Deteksi otomatis matriks persegi (2x2 s.d. 5x5) dan matriks augmented SPL
  n x (n+1) untuk tab Aturan Cramer.
- Dukungan parsing sistem persamaan linier (mis. "4x + 7y = 11") untuk tab Cramer.
- Ekstraksi opsional via Gemini Vision REST API (pure standard library urllib)
  untuk foto tulisan tangan atau foto kompleks.
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_BASE_DIR = Path(__file__).resolve().parent
if str(_BASE_DIR) not in sys.path:
    sys.path.insert(0, str(_BASE_DIR))

from matrix_core import format_fraction, parse_number

_NUMBER_PATTERN = re.compile(r"^[+-]?(?:\d+(?:\.\d+)?|\d+/\d+)$")


def _normalize_ocr_line(line: str) -> str:
    """Membersihkan satu baris hasil OCR sebelum tokenisasi angka."""
    text = line.strip()
    # Normalisasi tanda minus Unicode
    text = text.replace("−", "-").replace("–", "-").replace("—", "-")
    # Hapus kurung matriks dan pemisah visual
    text = re.sub(r"[\[\]\(\)\{\}\|;]", " ", text)
    # Ganti koma pemisah elemen (bukan koma desimal seperti 1,5) dengan spasi
    text = re.sub(r",\s+", " ", text)
    # Gabungkan tanda minus yang terpisah spasi dari angkanya, mis. "- 3" -> "-3"
    text = re.sub(r"(^|\s)-\s+(\d)", r"\1-\2", text)
    return text.strip()


def _clean_numeric_token(token: str) -> Optional[str]:
    """Memperbaiki salah baca OCR umum pada token angka lalu memvalidasinya."""
    t = token.strip().strip(",.:")
    if not t:
        return None
    # Koma desimal Indonesia (mis. 2,5 -> 2.5)
    if re.fullmatch(r"[+-]?\d+,\d+", t):
        t = t.replace(",", ".")

    # Perbaikan karakter mirip angka jika token dominan angka/simbol OCR
    replacements = str.maketrans(
        {
            "O": "0",
            "o": "0",
            "l": "1",
            "I": "1",
            "S": "5",
            "s": "5",
            "B": "8",
        }
    )
    candidate = t.translate(replacements)
    if _NUMBER_PATTERN.match(candidate):
        # Validasi via Fraction agar pecahan /0 tertolak
        try:
            frac = parse_number(candidate)
            return format_fraction(frac)
        except (ValueError, ZeroDivisionError):
            return None
    return None


def _try_parse_linear_equations(raw_text: str) -> Optional[Tuple[List[List[str]], List[str]]]:
    """
    Mencoba mem-parse teks berbentuk sistem persamaan linier, contoh:
        4x + 7y = 11
        2x + 6y = 8
    atau dengan x1, x2, x3.
    """
    lines = [ln.strip() for ln in raw_text.splitlines() if "=" in ln]
    if len(lines) < 2 or len(lines) > 5:
        return None

    term_re = re.compile(r"([+-]?\s*(?:\d+(?:[.,/]\d+)?)?)\s*([a-zA-Z]\d?)")
    parsed_eqs: List[Tuple[Dict[str, str], str]] = []
    var_order: List[str] = []

    for ln in lines:
        norm = ln.replace("−", "-").replace("–", "-").replace("—", "-")
        parts = norm.split("=")
        if len(parts) != 2:
            return None
        lhs, rhs = parts[0].strip(), parts[1].strip()
        rhs_val = _clean_numeric_token(rhs)
        if rhs_val is None:
            return None

        coeffs: Dict[str, str] = {}
        matches = list(term_re.finditer(lhs))
        if not matches:
            return None
        for m in matches:
            raw_coef = re.sub(r"\s+", "", m.group(1))
            var_name = m.group(2).lower()
            if var_name not in var_order:
                var_order.append(var_name)
            if raw_coef in ("", "+"):
                coef_val = "1"
            elif raw_coef == "-":
                coef_val = "-1"
            else:
                cleaned = _clean_numeric_token(raw_coef)
                if cleaned is None:
                    return None
                coef_val = cleaned
            coeffs[var_name] = coef_val
        parsed_eqs.append((coeffs, rhs_val))

    n = len(parsed_eqs)
    if len(var_order) != n:
        return None

    var_order.sort()
    matrix_a: List[List[str]] = []
    vector_b: List[str] = []
    for coeffs, rhs_val in parsed_eqs:
        matrix_a.append([coeffs.get(v, "0") for v in var_order])
        vector_b.append(rhs_val)

    return matrix_a, vector_b


def parse_ocr_text_to_matrix(
    raw_text: str,
    mode: str = "matrix",
    expected_size: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Mengonversi teks mentah hasil OCR menjadi matriks (dan vektor b jika mode='cramer').

    Parameters:
        raw_text: Teks hasil OCR dari foto.
        mode: 'matrix' (n x n), 'cramer' (n x (n+1) atau persamaan linier),
              atau 'hill' (2x2 atau 3x3 bilangan bulat).
        expected_size: Ukuran ordo n yang diharapkan (opsional, untuk membantu reshape).
    """
    if not raw_text or not raw_text.strip():
        raise ValueError("Tidak ada teks yang terbaca dari gambar. Coba foto yang lebih terang dan fokus.")

    # 1. Jika mode Cramer dan teks mengandung '=', coba parse sebagai SPL langsung
    if mode == "cramer" and "=" in raw_text:
        eq_res = _try_parse_linear_equations(raw_text)
        if eq_res is not None:
            mat_a, vec_b = eq_res
            return {
                "size": len(mat_a),
                "matrix": mat_a,
                "vector": vec_b,
                "detected_format": "linear_equations",
                "warnings": [],
            }

    # 2. Ekstrak angka per baris
    rows: List[List[str]] = []
    for raw_line in raw_text.splitlines():
        cleaned_line = _normalize_ocr_line(raw_line)
        if not cleaned_line:
            continue
        nums: List[str] = []
        for tok in cleaned_line.split():
            val = _clean_numeric_token(tok)
            if val is not None:
                nums.append(val)
        if nums:
            rows.append(nums)

    if not rows:
        raise ValueError(
            "Tidak ditemukan angka yang valid pada gambar. Pastikan angka terlihat jelas."
        )

    warnings: List[str] = []
    flat = [v for r in rows for v in r]

    # 3. Mode Cramer: cari matriks augmented n x (n+1) atau fallback matriks persegi n x n
    if mode == "cramer":
        n_rows = len(rows)
        if 2 <= n_rows <= 5 and all(len(r) == n_rows + 1 for r in rows):
            return {
                "size": n_rows,
                "matrix": [r[:n_rows] for r in rows],
                "vector": [r[n_rows] for r in rows],
                "detected_format": "augmented_matrix",
                "warnings": warnings,
            }
        # Cek reshape otomatis untuk n*(n+1)
        for cand_n in (expected_size, 2, 3, 4, 5):
            if cand_n and 2 <= cand_n <= 5 and len(flat) == cand_n * (cand_n + 1):
                reshaped = [
                    flat[i * (cand_n + 1) : (i + 1) * (cand_n + 1)]
                    for i in range(cand_n)
                ]
                warnings.append(
                    f"Baris OCR dirapikan otomatis menjadi matriks augmented {cand_n}×{cand_n + 1}."
                )
                return {
                    "size": cand_n,
                    "matrix": [r[:cand_n] for r in reshaped],
                    "vector": [r[cand_n] for r in reshaped],
                    "detected_format": "augmented_reshaped",
                    "warnings": warnings,
                }

    # 4. Mode Matriks persegi (termasuk Hill Cipher dan fallback Cramer jika hanya A yang difoto)
    n_rows = len(rows)
    if 2 <= n_rows <= 5 and all(len(r) == n_rows for r in rows):
        mat = rows
        size = n_rows
    else:
        # Coba reshape jika total angka adalah kuadrat sempurna (4, 9, 16, 25)
        root = int(math.isqrt(len(flat)))
        if 2 <= root <= 5 and root * root == len(flat):
            mat = [flat[i * root : (i + 1) * root] for i in range(root)]
            size = root
            warnings.append(
                f"Struktur baris OCR tidak seragam; {len(flat)} angka disusun ulang menjadi matriks {size}×{size}. Mohon periksa kembali."
            )
        else:
            row_shapes = ", ".join(str(len(r)) for r in rows)
            raise ValueError(
                f"Jumlah angka yang terbaca ({len(flat)} angka; kolom per baris: [{row_shapes}]) "
                "belum membentuk matriks persegi 2×2 s.d. 5×5"
                + (" atau augmented n×(n+1)." if mode == "cramer" else ".")
                + " Anda dapat mengedit teks hasil OCR di bawah lalu klik 'Parse Ulang'."
            )

    if mode == "hill" and size not in (2, 3):
        raise ValueError(
            f"Matriks kunci Hill Cipher harus berukuran 2×2 atau 3×3 (terbaca {size}×{size})."
        )

    result: Dict[str, Any] = {
        "size": size,
        "matrix": mat,
        "detected_format": "square_matrix",
        "warnings": warnings,
    }
    if mode == "cramer":
        result["vector"] = ["0"] * size
        warnings.append(
            "Hanya matriks koefisien A yang terdeteksi; vektor konstanta b diisi 0 (silakan sesuaikan)."
        )
    return result


def _load_env_key(env_name: str = "GEMINI_API_KEY") -> str:
    """Membaca API key dari environment variable atau file .env lokal di folder proyek."""
    val = os.environ.get(env_name, "").strip()
    if val:
        return val
    env_file = _BASE_DIR / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == env_name:
                return v.strip().strip('"').strip("'")
    return ""


def extract_matrix_with_gemini(
    image_base64: str,
    mime_type: str = "image/jpeg",
    api_key: Optional[str] = None,
    mode: str = "matrix",
) -> Dict[str, Any]:
    """
    Mengekstrak matriks dari foto (cetak maupun tulisan tangan) menggunakan
    Gemini Vision REST API tanpa pustaka pihak ketiga.
    """
    key = (api_key or "").strip() or _load_env_key("GEMINI_API_KEY")
    if not key:
        raise ValueError(
            "API key Gemini belum diisi. Masukkan API key di form atau set environment variable GEMINI_API_KEY, "
            "atau gunakan Mode OCR Otomatis Gratis."
        )

    # Bersihkan prefix data URL jika ada (mis. "data:image/png;base64,...")
    if "," in image_base64 and image_base64.startswith("data:"):
        header, image_base64 = image_base64.split(",", 1)
        m = re.search(r"data:([^;]+);base64", header)
        if m:
            mime_type = m.group(1)

    if mode == "cramer":
        instruction = (
            "Baca foto ini yang berisi matriks augmented SPL [A|b] atau sistem persamaan linier Ax = b. "
            "Kembalikan HANYA JSON valid tanpa markdown dengan format: "
            '{"matrix": [["a11","a12"], ["a21","a22"]], "vector": ["b1","b2"]}. '
            "Gunakan string angka bulat, desimal, atau pecahan seperti '-3/4'. "
            "Jika hanya ada matriks persegi A tanpa b, isi vector dengan array kosong []."
        )
    else:
        instruction = (
            "Baca foto ini yang berisi sebuah matriks persegi (2x2 sampai 5x5). "
            "Kembalikan HANYA JSON valid tanpa markdown dengan format: "
            '{"matrix": [["a11","a12"], ["a21","a22"]]}. '
            "Gunakan string angka bulat, desimal, atau pecahan seperti '-3/4'."
        )

    preferred_model = _load_env_key("GEMINI_MODEL") or "gemini-3.5-flash-lite"
    candidate_models = [preferred_model]
    for fallback in ("gemini-3.5-flash-lite", "gemini-2.5-flash"):
        if fallback not in candidate_models:
            candidate_models.append(fallback)

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": instruction},
                    {"inline_data": {"mime_type": mime_type, "data": image_base64}},
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.0,
            "responseMimeType": "application/json",
        },
    }
    encoded_payload = json.dumps(payload).encode("utf-8")

    body = None
    last_error = ""
    for model_name in candidate_models:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model_name}:generateContent?key={key}"
        )
        req = urllib.request.Request(
            url,
            data=encoded_payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                break
        except urllib.error.HTTPError as exc:
            err_detail = exc.read().decode("utf-8", errors="ignore")
            last_error = f"Gagal memanggil Gemini API (HTTP {exc.code}): {err_detail[:220]}"
            if exc.code == 404:
                continue
            raise ValueError(last_error) from exc
        except urllib.error.URLError as exc:
            raise ValueError(f"Tidak dapat terhubung ke Gemini API: {exc.reason}") from exc

    if body is None:
        raise ValueError(last_error or "Gagal memanggil Gemini API.")

    try:
        raw_json = body["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(raw_json)
    except (KeyError, IndexError, json.JSONDecodeError) as exc:
        raise ValueError("Respon Gemini Vision tidak dapat diparsing sebagai JSON matriks.") from exc

    matrix = parsed.get("matrix")
    if not isinstance(matrix, list) or not matrix:
        raise ValueError("Gemini Vision tidak menemukan matriks pada gambar tersebut.")

    # Validasi & normalisasi angka
    norm_matrix: List[List[str]] = [
        [format_fraction(parse_number(val)) for val in row] for row in matrix
    ]
    size = len(norm_matrix)
    if size < 2 or size > 5 or any(len(r) != size for r in norm_matrix):
        raise ValueError(
            f"Matriks yang diekstrak harus berbentuk persegi 2×2 s.d. 5×5 (terdeteksi {size} baris)."
        )
    if mode == "hill" and size not in (2, 3):
        raise ValueError(f"Matriks kunci Hill Cipher harus 2×2 atau 3×3 (terdeteksi {size}×{size}).")

    result: Dict[str, Any] = {
        "size": size,
        "matrix": norm_matrix,
        "detected_format": "gemini_vision",
        "warnings": [],
    }
    if mode == "cramer":
        vec = parsed.get("vector") or []
        if len(vec) == size:
            result["vector"] = [format_fraction(parse_number(v)) for v in vec]
        else:
            result["vector"] = ["0"] * size
            result["warnings"].append("Vektor b tidak terdeteksi pada foto; diisi 0.")

    return result
