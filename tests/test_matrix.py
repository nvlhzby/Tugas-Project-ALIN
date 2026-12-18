"""
tests/test_matrix.py
Pengujian otomatis (unittest) untuk Proyek 2 Aljabar Linier:
- Kasus Uji 1: Matriks 2x2 invertible (Determinan, Invers Adjoin & Gauss-Jordan, SPL Cramer)
- Kasus Uji 2: Matriks 3x3 invertible (Determinan, Invers Adjoin & Gauss-Jordan, SPL Cramer)
- Kasus Uji 3: Matriks 3x3 singular (det = 0, validasi penolakan invers & Cramer)
- Kasus Uji 4: Matriks 4x4 invertible (uji generalitas rekursi kofaktor n x n)
- Studi Kasus Nyata: Hill Cipher 2x2 dan 3x3 (validasi kunci, enkripsi, dekripsi, verifikasi Cramer)
- Pengujian Integrasi HTTP API (endpoint /api/determinant, /api/inverse, /api/cramer, /api/hill/*)
"""

from __future__ import annotations

import json
import sys
import threading
import unittest
from fractions import Fraction
from pathlib import Path
from urllib.request import Request, urlopen

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_server  # noqa: E402
from hill_cipher import hill_decrypt, hill_encrypt, key_matrix_analysis  # noqa: E402
from ocr_parser import parse_ocr_text_to_matrix  # noqa: E402
from matrix_core import (  # noqa: E402
    determinant_cofactor,
    identity_matrix,
    inverse_adjoint,
    inverse_gauss_jordan,
    multiply_matrices,
    parse_matrix,
    solve_cramer,
)


class TestMatrixCore(unittest.TestCase):
    def test_kasus_1_matriks_2x2_invertible(self) -> None:
        """Kasus Uji 1 (2x2): A = [[4, 7], [2, 6]], b = [11, 8]."""
        A = parse_matrix([[4, 7], [2, 6]])
        det, steps = determinant_cofactor(A, record_steps=True)
        # Manual: 4*6 - 7*2 = 24 - 14 = 10
        self.assertEqual(det, Fraction(10))
        self.assertTrue(len(steps) > 0)

        inv_adj = inverse_adjoint(A)["inverse"]
        inv_gj = inverse_gauss_jordan(A)["inverse"]
        expected_inv = [
            [Fraction(3, 5), Fraction(-7, 10)],
            [Fraction(-1, 5), Fraction(2, 5)],
        ]
        self.assertEqual(inv_adj, expected_inv)
        self.assertEqual(inv_gj, expected_inv)
        self.assertEqual(multiply_matrices(A, inv_adj), identity_matrix(2))

        # SPL: 4x1 + 7x2 = 11; 2x1 + 6x2 = 8 -> x1 = 1, x2 = 1
        cramer = solve_cramer(A, [11, 8])
        self.assertEqual(cramer["det_a"], Fraction(10))
        self.assertEqual(cramer["solution"], [Fraction(1), Fraction(1)])
        self.assertTrue(cramer["verified"])

    def test_kasus_2_matriks_3x3_invertible(self) -> None:
        """Kasus Uji 2 (3x3): A = [[2, -1, 0], [-1, 2, -1], [0, -1, 2]], b = [1, 0, 1]."""
        A = parse_matrix([[2, -1, 0], [-1, 2, -1], [0, -1, 2]])
        det, _ = determinant_cofactor(A, record_steps=True)
        # Manual: 2(4-1) - (-1)(-2-0) + 0 = 6 - 2 = 4
        self.assertEqual(det, Fraction(4))

        inv_adj = inverse_adjoint(A)["inverse"]
        inv_gj = inverse_gauss_jordan(A)["inverse"]
        expected_inv = [
            [Fraction(3, 4), Fraction(1, 2), Fraction(1, 4)],
            [Fraction(1, 2), Fraction(1, 1), Fraction(1, 2)],
            [Fraction(1, 4), Fraction(1, 2), Fraction(3, 4)],
        ]
        self.assertEqual(inv_adj, expected_inv)
        self.assertEqual(inv_gj, expected_inv)
        self.assertEqual(multiply_matrices(A, inv_adj), identity_matrix(3))

        # SPL: x1 = 1, x2 = 1, x3 = 1
        cramer = solve_cramer(A, [1, 0, 1])
        self.assertEqual(cramer["solution"], [Fraction(1), Fraction(1), Fraction(1)])
        self.assertTrue(cramer["verified"])

    def test_kasus_3_matriks_3x3_singular(self) -> None:
        """Kasus Uji 3 (3x3 Singular): A = [[1, 2, 3], [4, 5, 6], [7, 8, 9]] -> det = 0."""
        A = parse_matrix([[1, 2, 3], [4, 5, 6], [7, 8, 9]])
        det, _ = determinant_cofactor(A, record_steps=True)
        self.assertEqual(det, Fraction(0))

        with self.assertRaises(ValueError):
            inverse_adjoint(A)
        with self.assertRaises(ValueError):
            inverse_gauss_jordan(A)
        with self.assertRaises(ValueError):
            solve_cramer(A, [6, 15, 24])

    def test_kasus_4_matriks_4x4_invertible(self) -> None:
        """Kasus Uji 4 (4x4): menguji ekspansi kofaktor rekursif dan invers ordo 4."""
        A = parse_matrix(
            [
                [1, 2, 0, 1],
                [0, 1, 2, 1],
                [1, 0, 1, 2],
                [2, 1, 1, 0],
            ]
        )
        det, _ = determinant_cofactor(A)
        # Manual: det(A) = 1*(1) - 2*(7) + 0 - 1*(3) = -16
        self.assertEqual(det, Fraction(-16))

        inv_adj = inverse_adjoint(A)["inverse"]
        inv_gj = inverse_gauss_jordan(A)["inverse"]
        self.assertEqual(inv_adj, inv_gj)
        self.assertEqual(multiply_matrices(A, inv_adj), identity_matrix(4))

        cramer = solve_cramer(A, [4, 4, 4, 4])
        self.assertEqual(
            cramer["solution"],
            [Fraction(1), Fraction(1), Fraction(1), Fraction(1)],
        )
        self.assertTrue(cramer["verified"])


class TestHillCipherCaseStudy(unittest.TestCase):
    def test_hill_cipher_2x2_roundtrip(self) -> None:
        """Studi Kasus Hill Cipher 2x2: kunci K = [[3, 3], [2, 5]], det = 9, gcd(9,26)=1."""
        key = [[3, 3], [2, 5]]
        analysis = key_matrix_analysis(key)
        self.assertEqual(analysis["det"], 9)
        self.assertEqual(analysis["gcd_26"], 1)
        self.assertEqual(analysis["det_inv_mod"], 3)  # 9 * 3 = 27 ≡ 1 (mod 26)
        self.assertEqual(analysis["inverse_key"], [[15, 17], [20, 9]])
        self.assertEqual(analysis["verify_identity_mod26"], [[1, 0], [0, 1]])

        enc = hill_encrypt("ALJABARLINIER", key)
        self.assertEqual(enc["padded_plaintext"], "ALJABARLINIERX")
        dec = hill_decrypt(enc["ciphertext"], key)
        self.assertEqual(dec["plaintext"], "ALJABARLINIERX")
        # Verifikasi blok 1 via Aturan Cramer mod 26 harus cocok dengan "AL"
        self.assertEqual(dec["cramer_block1_verification"]["recovered_text"], "AL")

    def test_hill_cipher_3x3_roundtrip(self) -> None:
        """Studi Kasus Hill Cipher 3x3: kunci klasik K = [[6,24,1],[13,16,10],[20,17,15]]."""
        key = [[6, 24, 1], [13, 16, 10], [20, 17, 15]]
        analysis = key_matrix_analysis(key)
        self.assertEqual(analysis["det_mod"], 25)
        self.assertEqual(analysis["gcd_26"], 1)
        self.assertEqual(
            analysis["verify_identity_mod26"],
            [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
        )

        enc = hill_encrypt("INFORMATIKA", key)
        dec = hill_decrypt(enc["ciphertext"], key)
        self.assertEqual(dec["plaintext"], enc["padded_plaintext"])
        self.assertEqual(dec["cramer_block1_verification"]["recovered_text"], "INF")

    def test_hill_cipher_rejects_invalid_key(self) -> None:
        """Menolak matriks kunci yang determinannya tidak koprima dengan 26."""
        with self.assertRaises(ValueError):
            key_matrix_analysis([[2, 4], [1, 4]])  # det = 4, gcd(4, 26) = 2 != 1


class TestWebAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server("127.0.0.1", 0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def _post(self, path: str, payload: dict) -> dict:
        data = json.dumps(payload).encode("utf-8")
        req = Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def test_api_endpoints(self) -> None:
        # 1. Determinan
        det_res = self._post("/api/determinant", {"matrix": [[4, 7], [2, 6]]})
        self.assertTrue(det_res["ok"])
        self.assertEqual(det_res["determinant"]["exact"], "10")

        # 2. Invers (kedua metode)
        inv_res = self._post(
            "/api/inverse",
            {"matrix": [[2, -1, 0], [-1, 2, -1], [0, -1, 2]], "method": "both"},
        )
        self.assertTrue(inv_res["ok"])
        self.assertTrue(inv_res["methods_match"])

        # 3. Cramer
        cr_res = self._post(
            "/api/cramer",
            {"matrix": [[4, 7], [2, 6]], "vector": [11, 8]},
        )
        self.assertTrue(cr_res["ok"])
        self.assertTrue(cr_res["verified"])
        self.assertEqual([x["exact"] for x in cr_res["solution"]], ["1", "1"])

        # 4. Hill Cipher
        enc_res = self._post(
            "/api/hill/encrypt",
            {"key": [[3, 3], [2, 5]], "text": "ALJABARLINIER"},
        )
        self.assertTrue(enc_res["ok"])
        dec_res = self._post(
            "/api/hill/decrypt",
            {"key": [[3, 3], [2, 5]], "text": enc_res["ciphertext"]},
        )
        self.assertTrue(dec_res["ok"])
        self.assertEqual(dec_res["plaintext"], "ALJABARLINIERX")

        # 5. OCR Parser API
        ocr_res = self._post(
            "/api/ocr/parse",
            {"text": "[ 2  −1  O | 1 ]\n[ - 1  2  -l | 0 ]\n[ 0  -1  2 | 1 ]", "mode": "cramer"},
        )
        self.assertTrue(ocr_res["ok"])
        self.assertEqual(ocr_res["size"], 3)
        self.assertEqual(
            ocr_res["matrix"],
            [["2", "-1", "0"], ["-1", "2", "-1"], ["0", "-1", "2"]],
        )
        self.assertEqual(ocr_res["vector"], ["1", "0", "1"])


class TestOcrParser(unittest.TestCase):
    def test_parse_noisy_square_matrix(self) -> None:
        raw = "[ 4  7 ]\n[ 2  6 ]"
        res = parse_ocr_text_to_matrix(raw, mode="matrix")
        self.assertEqual(res["size"], 2)
        self.assertEqual(res["matrix"], [["4", "7"], ["2", "6"]])

    def test_parse_ocr_typos_and_unicode_minus(self) -> None:
        raw = "| 2  − 1  O |\n| -l  2  -1 |\n| O  -1  2 |"
        res = parse_ocr_text_to_matrix(raw, mode="matrix")
        self.assertEqual(res["size"], 3)
        self.assertEqual(
            res["matrix"],
            [["2", "-1", "0"], ["-1", "2", "-1"], ["0", "-1", "2"]],
        )

    def test_parse_cramer_linear_equations(self) -> None:
        raw = "4x + 7y = 11\n2x + 6y = 8"
        res = parse_ocr_text_to_matrix(raw, mode="cramer")
        self.assertEqual(res["detected_format"], "linear_equations")
        self.assertEqual(res["size"], 2)
        self.assertEqual(res["matrix"], [["4", "7"], ["2", "6"]])
        self.assertEqual(res["vector"], ["11", "8"])

    def test_parse_reshape_flat_numbers(self) -> None:
        raw = "1 2 3 4\n5 6 7 8 9"
        res = parse_ocr_text_to_matrix(raw, mode="matrix")
        self.assertEqual(res["size"], 3)
        self.assertEqual(res["matrix"], [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"]])
        self.assertTrue(len(res["warnings"]) > 0)

    def test_parse_rejects_invalid_hill_size(self) -> None:
        raw = "1 0 0 0\n0 1 0 0\n0 0 1 0\n0 0 0 1"
        with self.assertRaises(ValueError):
            parse_ocr_text_to_matrix(raw, mode="hill")


if __name__ == "__main__":
    unittest.main(verbosity=2)
