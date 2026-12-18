"""
app.py
Server aplikasi UI lokal berbasis Python standard library untuk
Proyek 2 — Kalkulator Matriks (Determinan, Invers, Aturan Cramer, & Hill Cipher).

Cara menjalankan:
    python app.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from hill_cipher import hill_decrypt, hill_encrypt
from ocr_parser import extract_matrix_with_gemini, parse_ocr_text_to_matrix
from matrix_core import (
    determinant_cofactor,
    format_decimal,
    format_fraction,
    inverse_adjoint,
    inverse_gauss_jordan,
    multiply_matrices,
    parse_matrix,
    serialize_matrix,
    solve_cramer,
)

UI_FILE = BASE_DIR / "ui" / "index.html"


def handle_determinant(payload: Dict[str, Any]) -> Dict[str, Any]:
    matrix = parse_matrix(payload.get("matrix", []))
    det, steps = determinant_cofactor(matrix, record_steps=True)
    return {
        "ok": True,
        "size": len(matrix),
        "determinant": {
            "exact": format_fraction(det),
            "decimal": format_decimal(det),
        },
        "invertible": det != 0,
        "steps": steps,
    }


def handle_inverse(payload: Dict[str, Any]) -> Dict[str, Any]:
    matrix = parse_matrix(payload.get("matrix", []))
    method = payload.get("method", "both")

    result: Dict[str, Any] = {"ok": True, "size": len(matrix), "method": method}

    if method in ("adjoin", "both"):
        adj_res = inverse_adjoint(matrix)
        inv_mat = adj_res["inverse"]
        product = multiply_matrices(matrix, inv_mat)
        result["determinant"] = {
            "exact": format_fraction(adj_res["determinant"]),
            "decimal": format_decimal(adj_res["determinant"]),
        }
        result["adjoin"] = {
            "minors": serialize_matrix(adj_res["minors"]),
            "cofactors": serialize_matrix(adj_res["cofactors"]),
            "adjoint": serialize_matrix(adj_res["adjoint"]),
            "inverse": serialize_matrix(inv_mat),
            "steps": adj_res["steps"],
        }
        result["inverse"] = serialize_matrix(inv_mat)
        result["verification"] = serialize_matrix(product)

    if method in ("gauss_jordan", "both"):
        gj_res = inverse_gauss_jordan(matrix)
        inv_mat = gj_res["inverse"]
        product = multiply_matrices(matrix, inv_mat)
        result["gauss_jordan"] = {
            "inverse": serialize_matrix(inv_mat),
            "steps": gj_res["steps"],
        }
        if "inverse" not in result:
            result["inverse"] = serialize_matrix(inv_mat)
            result["verification"] = serialize_matrix(product)

    if method == "both":
        result["methods_match"] = (
            result["adjoin"]["inverse"]["exact"]
            == result["gauss_jordan"]["inverse"]["exact"]
        )

    return result


def handle_cramer(payload: Dict[str, Any]) -> Dict[str, Any]:
    matrix_a = parse_matrix(payload.get("matrix", []))
    vector_b = payload.get("vector", [])
    res = solve_cramer(matrix_a, vector_b)
    return {
        "ok": True,
        "size": len(matrix_a),
        "det_a": {
            "exact": format_fraction(res["det_a"]),
            "decimal": format_decimal(res["det_a"]),
        },
        "det_a_steps": res["det_a_steps"],
        "replaced_matrices": [
            {
                "variable": item["variable"],
                "matrix": serialize_matrix(item["matrix"]),
                "det": {
                    "exact": format_fraction(item["det"]),
                    "decimal": format_decimal(item["det"]),
                },
                "value": {
                    "exact": format_fraction(item["value"]),
                    "decimal": format_decimal(item["value"]),
                },
            }
            for item in res["replaced_matrices"]
        ],
        "solution": [
            {
                "variable": f"x{idx + 1}",
                "exact": format_fraction(val),
                "decimal": format_decimal(val),
            }
            for idx, val in enumerate(res["solution"])
        ],
        "verification_ax": [format_fraction(val) for val in res["verification_ax"]],
        "verified": res["verified"],
        "steps": res["steps"],
    }


def handle_hill_encrypt(payload: Dict[str, Any]) -> Dict[str, Any]:
    text = str(payload.get("text", ""))
    key = payload.get("key", [])
    res = hill_encrypt(text, key)
    return {"ok": True, **res}


def handle_hill_decrypt(payload: Dict[str, Any]) -> Dict[str, Any]:
    text = str(payload.get("text", ""))
    key = payload.get("key", [])
    res = hill_decrypt(text, key)
    return {"ok": True, **res}


def handle_ocr_parse(payload: Dict[str, Any]) -> Dict[str, Any]:
    raw_text = str(payload.get("text", ""))
    mode = str(payload.get("mode", "matrix"))
    expected_size = payload.get("expected_size")
    if expected_size is not None:
        expected_size = int(expected_size)
    res = parse_ocr_text_to_matrix(raw_text, mode=mode, expected_size=expected_size)
    return {"ok": True, **res}


def handle_ocr_vision(payload: Dict[str, Any]) -> Dict[str, Any]:
    image_b64 = str(payload.get("image", ""))
    mime_type = str(payload.get("mime_type", "image/jpeg"))
    api_key = payload.get("api_key")
    mode = str(payload.get("mode", "matrix"))
    if not image_b64:
        raise ValueError("Data gambar tidak boleh kosong.")
    res = extract_matrix_with_gemini(
        image_base64=image_b64,
        mime_type=mime_type,
        api_key=api_key,
        mode=mode,
    )
    return {"ok": True, **res}


ROUTES = {
    "/api/determinant": handle_determinant,
    "/api/inverse": handle_inverse,
    "/api/cramer": handle_cramer,
    "/api/hill/encrypt": handle_hill_encrypt,
    "/api/hill/decrypt": handle_hill_decrypt,
    "/api/ocr/parse": handle_ocr_parse,
    "/api/ocr/vision": handle_ocr_vision,
}


class MatrixAppHandler(BaseHTTPRequestHandler):
    """HTTP handler untuk melayani UI HTML dan endpoint JSON API."""

    def log_message(self, format: str, *args: Any) -> None:
        # Ringkas log agar terminal tetap bersih
        pass

    def _send_json(self, data: Dict[str, Any], status: int = HTTPStatus.OK) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            if not UI_FILE.exists():
                self.send_error(HTTPStatus.NOT_FOUND, "UI file tidak ditemukan.")
                return
            content = UI_FILE.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return

        if self.path == "/api/health":
            self._send_json({"ok": True, "app": "Kalkulator Matriks Proyek 2"})
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Endpoint tidak ditemukan.")

    def do_POST(self) -> None:
        handler = ROUTES.get(self.path)
        if handler is None:
            self._send_json(
                {"ok": False, "error": f"Endpoint '{self.path}' tidak dikenal."},
                status=HTTPStatus.NOT_FOUND,
            )
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            payload = json.loads(raw_body)
            response = handler(payload)
            self._send_json(response, status=HTTPStatus.OK)
        except ValueError as exc:
            self._send_json({"ok": False, "error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
        except Exception as exc:
            self._send_json(
                {"ok": False, "error": f"Kesalahan server: {exc}"},
                status=HTTPStatus.INTERNAL_SERVER_ERROR,
            )


def create_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), MatrixAppHandler)


def main() -> None:
    env_port = os.environ.get("PORT")
    default_host = "0.0.0.0" if env_port else "127.0.0.1"
    default_port = int(env_port) if env_port else 8000

    parser = argparse.ArgumentParser(
        description="Kalkulator Matriks Proyek 2 — Determinan, Invers, Aturan Cramer, & Hill Cipher"
    )
    parser.add_argument("--host", default=default_host, help=f"Host server (default: {default_host})")
    parser.add_argument("--port", type=int, default=default_port, help=f"Port server (default: {default_port})")
    parser.add_argument(
        "--no-browser", action="store_true", help="Jangan buka browser otomatis saat server mulai"
    )
    args = parser.parse_args()

    server = create_server(args.host, args.port)
    url = f"http://{args.host}:{args.port}"
    print("=" * 64)
    print("  Kalkulator Matriks — Proyek 2 Aljabar Linier (Python UI)")
    print(f"  Berjalan di: {url}")
    print("  Tekan Ctrl+C untuk menghentikan server.")
    print("=" * 64)

    if not args.no_browser and not env_port:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
