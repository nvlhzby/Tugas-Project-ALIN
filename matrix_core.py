"""
matrix_core.py
Modul inti perhitungan aljabar linier untuk Proyek 2:
- Determinan matriks (metode Ekspansi Kofaktor rekursif)
- Invers matriks (metode Adjoin dan metode Eliminasi Baris Gauss-Jordan)
- Penyelesaian Sistem Persamaan Linier / SPL (Aturan Cramer)

Menggunakan `fractions.Fraction` agar seluruh perhitungan bersifat eksak
tanpa galat pembulatan floating-point, sekaligus menyediakan format pecahan
dan desimal untuk tampilan UI dan verifikasi manual.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any, Dict, List, Sequence, Tuple, Union

NumberLike = Union[int, float, str, Fraction]
Matrix = List[List[Fraction]]


def parse_number(value: NumberLike) -> Fraction:
    """Mengonversi angka (int, float, string pecahan/desimal) ke Fraction eksak."""
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    if isinstance(value, float):
        return Fraction(str(value))
    text = str(value).strip().replace(",", ".")
    if not text:
        raise ValueError("Elemen matriks tidak boleh kosong.")
    try:
        return Fraction(text)
    except ValueError as exc:
        raise ValueError(f"Nilai tidak valid: '{value}'") from exc


def parse_matrix(raw_matrix: Sequence[Sequence[NumberLike]]) -> Matrix:
    """Memvalidasi dan mengonversi matriks 2D ke matriks Fraction."""
    if not raw_matrix or not raw_matrix[0]:
        raise ValueError("Matriks tidak boleh kosong.")
    rows = len(raw_matrix)
    cols = len(raw_matrix[0])
    matrix: Matrix = []
    for r_idx, row in enumerate(raw_matrix):
        if len(row) != cols:
            raise ValueError(
                f"Jumlah kolom pada baris {r_idx + 1} ({len(row)}) tidak konsisten dengan baris 1 ({cols})."
            )
        matrix.append([parse_number(val) for val in row])
    return matrix


def ensure_square(matrix: Matrix) -> int:
    """Memastikan matriks berbentuk persegi (n x n) dan mengembalikan ordo n."""
    n = len(matrix)
    if n == 0 or any(len(row) != n for row in matrix):
        raise ValueError("Matriks harus berbentuk persegi (n x n).")
    return n


def format_fraction(val: Fraction, decimal_places: int = 4) -> str:
    """Memformat Fraction sebagai bilangan bulat atau pecahan a/b."""
    if val.denominator == 1:
        return str(val.numerator)
    return f"{val.numerator}/{val.denominator}"


def format_decimal(val: Fraction, decimal_places: int = 4) -> str:
    """Memformat Fraction sebagai desimal yang rapi."""
    num = float(val)
    if abs(num - round(num)) < 1e-12:
        return str(int(round(num)))
    return f"{num:.{decimal_places}f}".rstrip("0").rstrip(".")


def serialize_matrix(matrix: Matrix, decimal_places: int = 4) -> Dict[str, Any]:
    """Mengonversi matriks Fraction ke representasi JSON-friendly (pecahan & desimal)."""
    return {
        "exact": [[format_fraction(v) for v in row] for row in matrix],
        "decimal": [[format_decimal(v, decimal_places) for v in row] for row in matrix],
    }


def submatrix(matrix: Matrix, remove_row: int, remove_col: int) -> Matrix:
    """Menghasilkan submatriks (n-1)x(n-1) dengan menghapus baris dan kolom tertentu."""
    return [
        [val for c_idx, val in enumerate(row) if c_idx != remove_col]
        for r_idx, row in enumerate(matrix)
        if r_idx != remove_row
    ]


def determinant_cofactor(
    matrix: Matrix,
    record_steps: bool = False,
    depth: int = 0,
) -> Tuple[Fraction, List[str]]:
    """
    Menghitung determinan matriks persegi n x n menggunakan Ekspansi Kofaktor
    sepanjang baris pertama (baris indeks 0).
    """
    n = ensure_square(matrix)
    steps: List[str] = []
    indent = "  " * depth

    if n == 1:
        val = matrix[0][0]
        if record_steps:
            steps.append(f"{indent}Ordo 1x1: det = {format_fraction(val)}")
        return val, steps

    if n == 2:
        a, b = matrix[0][0], matrix[0][1]
        c, d = matrix[1][0], matrix[1][1]
        det = a * d - b * c
        if record_steps:
            steps.append(
                f"{indent}Ordo 2x2: ({format_fraction(a)})({format_fraction(d)}) "
                f"- ({format_fraction(b)})({format_fraction(c)}) = {format_fraction(det)}"
            )
        return det, steps

    total = Fraction(0)
    term_summaries: List[str] = []

    if record_steps:
        steps.append(f"{indent}Ekspansi kofaktor baris ke-1 (ordo {n}x{n}):")

    for col in range(n):
        elem = matrix[0][col]
        sign = 1 if col % 2 == 0 else -1
        sub = submatrix(matrix, 0, col)
        minor_val, sub_steps = determinant_cofactor(sub, record_steps=record_steps, depth=depth + 1)
        cofactor_val = sign * minor_val
        contribution = elem * cofactor_val
        total += contribution

        if record_steps:
            sign_str = "+" if sign == 1 else "-"
            steps.append(
                f"{indent}  Kolom {col + 1}: a[1,{col + 1}] = {format_fraction(elem)}, "
                f"tanda = (-1)^(1+{col + 1}) = {sign_str}1, "
                f"M[1,{col + 1}] = {format_fraction(minor_val)}, "
                f"C[1,{col + 1}] = {format_fraction(cofactor_val)}, "
                f"kontribusi = {format_fraction(contribution)}"
            )
            if n <= 3:
                steps.extend(sub_steps)
            term_summaries.append(f"({format_fraction(contribution)})")

    if record_steps:
        steps.append(
            f"{indent}Total det = {' + '.join(term_summaries)} = {format_fraction(total)}"
        )

    return total, steps


def minor_and_cofactor_matrices(matrix: Matrix) -> Tuple[Matrix, Matrix]:
    """Menghitung matriks Minor M dan matriks Kofaktor C untuk matriks persegi."""
    n = ensure_square(matrix)
    if n == 1:
        return [[Fraction(1)]], [[Fraction(1)]]

    minors: Matrix = []
    cofactors: Matrix = []
    for i in range(n):
        minor_row: List[Fraction] = []
        cofactor_row: List[Fraction] = []
        for j in range(n):
            sub = submatrix(matrix, i, j)
            m_ij, _ = determinant_cofactor(sub, record_steps=False)
            sign = 1 if (i + j) % 2 == 0 else -1
            minor_row.append(m_ij)
            cofactor_row.append(sign * m_ij)
        minors.append(minor_row)
        cofactors.append(cofactor_row)
    return minors, cofactors


def transpose(matrix: Matrix) -> Matrix:
    """Menghasilkan transpos matriks."""
    if not matrix:
        return []
    return [[matrix[r][c] for r in range(len(matrix))] for c in range(len(matrix[0]))]


def multiply_matrices(a: Matrix, b: Matrix) -> Matrix:
    """Mengalikan dua matriks A (m x k) dan B (k x p)."""
    if not a or not b or len(a[0]) != len(b):
        raise ValueError("Dimensi matriks tidak sesuai untuk perkalian.")
    rows_a = len(a)
    cols_a = len(a[0])
    cols_b = len(b[0])
    result: Matrix = []
    for i in range(rows_a):
        row: List[Fraction] = []
        for j in range(cols_b):
            s = sum((a[i][k] * b[k][j] for k in range(cols_a)), Fraction(0))
            row.append(s)
        result.append(row)
    return result


def identity_matrix(n: int) -> Matrix:
    """Menghasilkan matriks identitas n x n."""
    return [
        [Fraction(1) if i == j else Fraction(0) for j in range(n)]
        for i in range(n)
    ]


def inverse_adjoint(matrix: Matrix) -> Dict[str, Any]:
    """
    Menghitung invers matriks menggunakan metode Adjoin:
    A^(-1) = (1 / det(A)) * adj(A), dengan adj(A) = C^T.
    """
    n = ensure_square(matrix)
    det, det_steps = determinant_cofactor(matrix, record_steps=True)
    if det == 0:
        raise ValueError(
            "Matriks bersifat singular (det(A) = 0), sehingga tidak memiliki invers."
        )

    minors, cofactors = minor_and_cofactor_matrices(matrix)
    adjoint = transpose(cofactors)
    inv: Matrix = [[val / det for val in row] for row in adjoint]

    steps = [
        f"1. Hitung determinan dengan ekspansi kofaktor: det(A) = {format_fraction(det)} (≠ 0, matriks invertible).",
        "2. Hitung matriks Minor M[i,j] = det(submatriks baris i, kolom j).",
        "3. Hitung matriks Kofaktor C[i,j] = (-1)^(i+j) * M[i,j].",
        "4. Bentuk matriks Adjoin adj(A) = C^T (transpos dari matriks kofaktor).",
        f"5. Kalikan setiap elemen adj(A) dengan 1/det(A) = 1/({format_fraction(det)}).",
    ]

    return {
        "method": "adjoin",
        "determinant": det,
        "determinant_steps": det_steps,
        "minors": minors,
        "cofactors": cofactors,
        "adjoint": adjoint,
        "inverse": inv,
        "steps": steps,
    }


def inverse_gauss_jordan(matrix: Matrix) -> Dict[str, Any]:
    """
    Menghitung invers matriks menggunakan Eliminasi Baris (Gauss-Jordan)
    pada matriks augmented [A | I] -> [I | A^(-1)].
    """
    n = ensure_square(matrix)
    aug: Matrix = [
        [matrix[i][j] for j in range(n)]
        + [Fraction(1) if i == j else Fraction(0) for j in range(n)]
        for i in range(n)
    ]
    steps: List[str] = ["Bentuk matriks augmented [A | I]."]

    for col in range(n):
        pivot_row = None
        for r in range(col, n):
            if aug[r][col] != 0:
                pivot_row = r
                break

        if pivot_row is None:
            raise ValueError(
                "Matriks bersifat singular (pivot bernilai 0), sehingga tidak memiliki invers."
            )

        if pivot_row != col:
            aug[col], aug[pivot_row] = aug[pivot_row], aug[col]
            steps.append(f"Tukar B{col + 1} <-> B{pivot_row + 1} untuk mendapatkan pivot tak nol.")

        pivot_val = aug[col][col]
        if pivot_val != 1:
            aug[col] = [val / pivot_val for val in aug[col]]
            steps.append(f"B{col + 1} <- B{col + 1} / ({format_fraction(pivot_val)}) agar pivot menjadi 1.")

        for r in range(n):
            if r != col and aug[r][col] != 0:
                factor = aug[r][col]
                aug[r] = [aug[r][c] - factor * aug[col][c] for c in range(2 * n)]
                steps.append(
                    f"B{r + 1} <- B{r + 1} - ({format_fraction(factor)}) * B{col + 1} "
                    f"untuk mengenolkan kolom {col + 1}."
                )

    inv: Matrix = [row[n:] for row in aug]
    steps.append("Sisi kiri telah menjadi matriks identitas I; sisi kanan adalah A^(-1).")
    return {
        "method": "gauss_jordan",
        "inverse": inv,
        "steps": steps,
    }


def solve_cramer(matrix_a: Matrix, vector_b: Sequence[NumberLike]) -> Dict[str, Any]:
    """
    Menyelesaikan Sistem Persamaan Linier A*x = b menggunakan Aturan Cramer:
    x_i = det(A_i) / det(A), untuk i = 1..n.
    """
    n = ensure_square(matrix_a)
    b = [parse_number(v) for v in vector_b]
    if len(b) != n:
        raise ValueError(
            f"Panjang vektor konstanta b ({len(b)}) harus sama dengan ordo matriks A ({n})."
        )

    det_a, det_a_steps = determinant_cofactor(matrix_a, record_steps=True)
    if det_a == 0:
        raise ValueError(
            "det(A) = 0, sehingga Aturan Cramer tidak dapat diterapkan "
            "(SPL tidak memiliki solusi tunggal: bisa tak hingga solusi atau tidak konsisten)."
        )

    replaced_matrices: List[Dict[str, Any]] = []
    solution: List[Fraction] = []
    steps: List[str] = [f"1. Hitung determinan matriks koefisien: det(A) = {format_fraction(det_a)} (≠ 0)."]

    for col in range(n):
        a_i = [
            [b[r] if c == col else matrix_a[r][c] for c in range(n)]
            for r in range(n)
        ]
        det_i, _ = determinant_cofactor(a_i, record_steps=False)
        x_i = det_i / det_a
        solution.append(x_i)
        replaced_matrices.append(
            {
                "variable": f"x{col + 1}",
                "matrix": a_i,
                "det": det_i,
                "value": x_i,
            }
        )
        steps.append(
            f"{col + 2}. Ganti kolom ke-{col + 1} dengan vektor b -> det(A{col + 1}) = "
            f"{format_fraction(det_i)}, sehingga x{col + 1} = {format_fraction(det_i)} / "
            f"{format_fraction(det_a)} = {format_fraction(x_i)}."
        )

    # Verifikasi A * x = b
    x_col = [[v] for v in solution]
    ax = [row[0] for row in multiply_matrices(matrix_a, x_col)]
    verified = all(ax[i] == b[i] for i in range(n))

    return {
        "det_a": det_a,
        "det_a_steps": det_a_steps,
        "replaced_matrices": replaced_matrices,
        "solution": solution,
        "verification_ax": ax,
        "verified": verified,
        "steps": steps,
    }
