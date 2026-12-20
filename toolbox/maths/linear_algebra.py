"""
toolbox/maths/linear_algebra.py

Vectors and matrices (high school). Later phases add vector spaces,
eigenvalues, diagonalisation and decompositions.

    Vectors    vector_analysis (sum, difference, dot and cross products, angle,
               projection, ...), unit_vector, scalar_triple_product
    Matrices   matrix_add, matrix_subtract, matrix_multiply, matrix_scalar_multiply,
               matrix_power, transpose, determinant (with cofactor working),
               minors_and_cofactors, adjoint, matrix_inverse, matrix_type,
               solve_linear_system (matrix method or Cramer's rule)

Matrices are lists of rows, e.g. [[1, 2], [3, 4]]. Entries may be numbers
or exact text such as "1/3" or "sqrt(2)". Results are exact; each matrix
result comes as {"exact": [[...]], "decimal": [[...]]}.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

from ..errors import ToolboxError
from ._core import brief, clean, integer, operation, pretty, sympy, sympy_number, time_limited


MAX_SIZE = 12          # largest rows/columns for exact matrix work
MAX_VECTOR = 1000      # longest vector


def to_matrix(value, name="matrix"):
    """
    Check and convert a list of rows into an exact SymPy matrix.

    Inputs:
        value (list[list]): Rows of numbers or numeric text.
        name (str):         Name for error messages.

    Returns:
        sympy.Matrix: The matrix.

    Raises:
        ToolboxError: If rows are missing, uneven, too big, or not numbers.
    """
    if not isinstance(value, (list, tuple)) or not value or not all(isinstance(r, (list, tuple)) for r in value):
        raise ToolboxError(f"'{name}' must be a list of rows, e.g. [[1, 2], [3, 4]].")
    width = len(value[0])
    if width == 0 or any(len(r) != width for r in value):
        raise ToolboxError(f"Every row of '{name}' must have the same, non-zero length.")
    if len(value) > MAX_SIZE or width > MAX_SIZE:
        raise ToolboxError(f"Matrices are limited to {MAX_SIZE}×{MAX_SIZE} for exact work.")
    rows = [[sympy_number(v, f"{name}[{i}][{j}]") for j, v in enumerate(r)] for i, r in enumerate(value)]
    return sympy().Matrix(rows)


def to_vector(value, name="vector"):
    """
    Check and convert a list of numbers into an exact column vector.

    Inputs:
        value (list): Components, e.g. [1, 2, 3].
        name (str):   Name for error messages.

    Returns:
        sympy.Matrix: Column vector.
    """
    if not isinstance(value, (list, tuple)) or not 1 <= len(value) <= MAX_VECTOR:
        raise ToolboxError(f"'{name}' must be a list of 1 to {MAX_VECTOR} numbers, e.g. [1, 2, 3].")
    return sympy().Matrix([sympy_number(v, f"{name}[{i}]") for i, v in enumerate(value)])


def matrix_result(m):
    """
    Describe a matrix exactly and as decimals.

    Inputs:
        m (sympy.Matrix): The matrix.

    Returns:
        dict: {"exact": [["1/2", ...], ...], "decimal": [[0.5, ...], ...],
               "rows": int, "columns": int}
    """
    sp = sympy()
    exact = [[str(sp.simplify(m[i, j])) for j in range(m.cols)] for i in range(m.rows)]
    decimal = [[brief(sp.simplify(m[i, j]))["decimal"] for j in range(m.cols)] for i in range(m.rows)]
    return {"exact": exact, "decimal": decimal, "rows": m.rows, "columns": m.cols}


def _vector_list(v):
    """
    Exact components of a vector as text.

    Inputs:
        v (sympy.Matrix): Column vector.

    Returns:
        list[str]: Components.
    """
    return [str(sympy().simplify(x)) for x in v]


# ---------------------------------------------------------------------------
# Vectors
# ---------------------------------------------------------------------------

@operation("high", "Vectors", "vector_analysis([1, 2, 2], [3, 0, 4])")
def vector_analysis(u, v):
    """
    Everything about two vectors of the same size: sum, difference,
    magnitudes, dot product, angle between them, projections, and the cross
    product and parallelogram area for 3D vectors.

    Inputs:
        u (list[number | str]): First vector, e.g. [1, 2, 2].
        v (list[number | str]): Second vector, same length.

    Returns:
        dict: {"sum", "difference", "magnitude_u", "magnitude_v", "dot_product",
               "angle_degrees", "perpendicular", "parallel",
               "scalar_projection_u_on_v", "vector_projection_u_on_v",
               "cross_product" (3D only), "parallelogram_area" (3D/2D)}
    """
    sp = sympy()
    a, b = to_vector(u, "u"), to_vector(v, "v")
    if a.rows != b.rows:
        raise ToolboxError("Both vectors must have the same number of components.")
    dot = sp.simplify(a.dot(b))
    mag_a, mag_b = sp.sqrt(sp.simplify(a.dot(a))), sp.sqrt(sp.simplify(b.dot(b)))
    result = {"sum": _vector_list(a + b), "difference": _vector_list(a - b), "magnitude_u": brief(mag_a),
              "magnitude_v": brief(mag_b), "dot_product": brief(dot), "perpendicular": dot == 0}
    if mag_a != 0 and mag_b != 0:
        cos_angle = sp.simplify(dot / (mag_a * mag_b))
        result["angle_degrees"] = brief(sp.simplify(sp.acos(cos_angle) * 180 / sp.pi))
        result["parallel"] = bool(sp.simplify(abs(cos_angle) - 1) == 0)
        result["scalar_projection_u_on_v"] = brief(sp.radsimp(dot / mag_b))
        result["vector_projection_u_on_v"] = _vector_list(dot / mag_b ** 2 * b)
    if a.rows == 3:
        cross = a.cross(b)
        result["cross_product"] = _vector_list(cross)
        result["parallelogram_area"] = brief(sp.sqrt(sp.simplify(cross.dot(cross))))
    elif a.rows == 2:
        result["parallelogram_area"] = brief(abs(a[0] * b[1] - a[1] * b[0]))
    return result


@operation("high", "Vectors", "unit_vector([3, 4])")
def unit_vector(v):
    """
    Unit vector (length 1) in the same direction as v.

    Inputs:
        v (list[number | str]): The vector (not the zero vector).

    Returns:
        dict: {"unit_vector": ["3/5", "4/5"], "magnitude": {"exact": "5", ...}}
    """
    sp = sympy()
    a = to_vector(v, "v")
    magnitude = sp.sqrt(sp.simplify(a.dot(a)))
    if magnitude == 0:
        raise ToolboxError("The zero vector has no direction, so it has no unit vector.")
    return {"unit_vector": [str(sp.radsimp(x / magnitude)) for x in a], "magnitude": brief(magnitude)}


@operation("high", "Vectors", "scalar_triple_product([1, 0, 0], [0, 1, 0], [0, 0, 1])")
def scalar_triple_product(a, b, c):
    """
    Scalar triple product a · (b × c): the (signed) volume of the
    parallelepiped on a, b, c. Zero means the vectors are coplanar.

    Inputs:
        a, b, c (list[number | str]): Three 3D vectors.

    Returns:
        dict: {"value": {...}, "volume": {...}, "coplanar": False}
    """
    x, y, z = to_vector(a, "a"), to_vector(b, "b"), to_vector(c, "c")
    if not x.rows == y.rows == z.rows == 3:
        raise ToolboxError("All three vectors must be 3D.")
    value = sympy().simplify(x.dot(y.cross(z)))
    return {"value": brief(value), "volume": brief(abs(value)), "coplanar": value == 0}


# ---------------------------------------------------------------------------
# Matrices
# ---------------------------------------------------------------------------

@operation("high", "Matrices and determinants", "matrix_add([[1, 2], [3, 4]], [[5, 6], [7, 8]])")
def matrix_add(a, b):
    """
    Add two matrices of the same size.

    Inputs:
        a (list[list]): First matrix.
        b (list[list]): Second matrix (same size).

    Returns:
        dict: matrix_result() of A + B.
    """
    A, B = to_matrix(a, "a"), to_matrix(b, "b")
    if A.shape != B.shape:
        raise ToolboxError(f"Matrices must be the same size to add ({A.rows}×{A.cols} vs {B.rows}×{B.cols}).")
    return matrix_result(A + B)


@operation("high", "Matrices and determinants", "matrix_subtract([[5, 6], [7, 8]], [[1, 2], [3, 4]])")
def matrix_subtract(a, b):
    """
    Subtract one matrix from another of the same size.

    Inputs:
        a (list[list]): Matrix to subtract from.
        b (list[list]): Matrix to subtract (same size).

    Returns:
        dict: matrix_result() of A − B.
    """
    A, B = to_matrix(a, "a"), to_matrix(b, "b")
    if A.shape != B.shape:
        raise ToolboxError("Matrices must be the same size to subtract.")
    return matrix_result(A - B)


@operation("high", "Matrices and determinants", "matrix_multiply([[1, 2], [3, 4]], [[5], [6]])")
def matrix_multiply(a, b):
    """
    Multiply two matrices (columns of A must equal rows of B).

    Inputs:
        a (list[list]): m×n matrix.
        b (list[list]): n×p matrix.

    Returns:
        dict: matrix_result() of the m×p product AB.
    """
    A, B = to_matrix(a, "a"), to_matrix(b, "b")
    if A.cols != B.rows:
        raise ToolboxError(f"Cannot multiply a {A.rows}×{A.cols} by a {B.rows}×{B.cols} matrix "
                           f"(columns of A must equal rows of B).")
    return matrix_result(A * B)


@operation("high", "Matrices and determinants", "matrix_scalar_multiply('1/2', [[2, 4], [6, 8]])")
def matrix_scalar_multiply(k, a):
    """
    Multiply every entry of a matrix by a number.

    Inputs:
        k (number | str): The number.
        a (list[list]):   The matrix.

    Returns:
        dict: matrix_result() of kA.
    """
    return matrix_result(sympy_number(k, "k") * to_matrix(a, "a"))


@operation("high", "Matrices and determinants", "matrix_power([[1, 1], [1, 0]], 10)")
def matrix_power(a, n):
    """
    Raise a square matrix to a whole-number power (negative powers use the inverse).

    Inputs:
        a (list[list]): Square matrix.
        n (int):        Power (-100 to 100).

    Returns:
        dict: matrix_result() of Aⁿ.
    """
    A = to_matrix(a, "a")
    integer(n, "n", -100, 100)
    if not A.is_square:
        raise ToolboxError("Only square matrices can be raised to a power.")
    if n < 0 and A.det() == 0:
        raise ToolboxError("A singular matrix has no inverse, so negative powers are undefined.")
    return matrix_result(A ** n)


@operation("high", "Matrices and determinants", "transpose([[1, 2, 3], [4, 5, 6]])")
def transpose(a):
    """
    Transpose: swap rows and columns.

    Inputs:
        a (list[list]): The matrix.

    Returns:
        dict: matrix_result() of Aᵀ.
    """
    return matrix_result(to_matrix(a, "a").T)


@operation("high", "Matrices and determinants", "determinant([[2, -3, 1], [2, 0, -1], [1, 4, 5]])")
@time_limited()
def determinant(a):
    """
    Determinant of a square matrix, with the cofactor expansion along the
    first row shown as working.

    Inputs:
        a (list[list]): Square matrix (up to 12×12).

    Returns:
        dict: {"determinant": {"exact": "49", "decimal": 49.0},
               "working": "2·(0·5 - (-1)·4) - (-3)·(...) + 1·(...)" (3×3 or smaller),
               "singular": False}
    """
    sp = sympy()
    A = to_matrix(a, "a")
    if not A.is_square:
        raise ToolboxError("Only square matrices have a determinant.")
    value = sp.simplify(A.det())
    working = None
    if A.rows == 2:
        working = f"({A[0, 0]})·({A[1, 1]}) - ({A[0, 1]})·({A[1, 0]})"
    elif A.rows == 3:
        terms = []
        for j in range(3):
            sign = "+" if j % 2 == 0 else "-"
            terms.append(f"{sign} ({A[0, j]})·[{sp.simplify(A.minor(0, j))}]")
        working = " ".join(terms).lstrip("+ ")
    return {"determinant": brief(value), "working": working, "singular": value == 0}


@operation("high", "Matrices and determinants", "minors_and_cofactors([[1, 2], [3, 4]])")
def minors_and_cofactors(a):
    """
    Matrix of minors and matrix of cofactors of a square matrix.

    Inputs:
        a (list[list]): Square matrix (2×2 or larger).

    Returns:
        dict: {"minors": matrix_result(), "cofactors": matrix_result()}
    """
    sp = sympy()
    A = to_matrix(a, "a")
    if not A.is_square or A.rows < 2:
        raise ToolboxError("Minors and cofactors need a square matrix of size 2×2 or larger.")
    minors = sp.Matrix(A.rows, A.cols, lambda i, j: A.minor(i, j))
    cofactors = sp.Matrix(A.rows, A.cols, lambda i, j: A.cofactor(i, j))
    return {"minors": matrix_result(minors), "cofactors": matrix_result(cofactors)}


@operation("high", "Matrices and determinants", "adjoint([[1, 2], [3, 4]])")
def adjoint(a):
    """
    Adjoint (adjugate) of a square matrix: the transpose of the cofactor matrix.

    Inputs:
        a (list[list]): Square matrix.

    Returns:
        dict: matrix_result() of adj(A).
    """
    A = to_matrix(a, "a")
    if not A.is_square:
        raise ToolboxError("Only square matrices have an adjoint.")
    return matrix_result(A.adjugate())


@operation("high", "Matrices and determinants", "matrix_inverse([[2, 1], [7, 4]])")
@time_limited()
def matrix_inverse(a):
    """
    Inverse of a square matrix, A⁻¹ = adj(A) / det(A), with exact fractions.

    Inputs:
        a (list[list]): Square, non-singular matrix.

    Returns:
        dict: {"inverse": matrix_result(), "determinant": {...}}

    Raises:
        ToolboxError: If the matrix is singular (determinant 0).
    """
    A = to_matrix(a, "a")
    if not A.is_square:
        raise ToolboxError("Only square matrices can have an inverse.")
    det = sympy().simplify(A.det())
    if det == 0:
        raise ToolboxError("This matrix is singular (determinant 0), so it has no inverse.")
    return {"inverse": matrix_result(A.inv()), "determinant": brief(det)}


@operation("high", "Matrices and determinants", "matrix_type([[1, 0], [0, 1]])")
def matrix_type(a):
    """
    Describe a matrix: its order and which special types it is.

    Inputs:
        a (list[list]): The matrix.

    Returns:
        dict: {"order": "2×2", "square", "symmetric", "skew_symmetric", "diagonal",
               "scalar", "identity", "zero", "upper_triangular", "lower_triangular",
               "orthogonal", "singular", "row_matrix", "column_matrix"}
    """
    sp = sympy()
    A = to_matrix(a, "a")
    square = A.is_square
    result = {"order": f"{A.rows}×{A.cols}", "square": square, "row_matrix": A.rows == 1,
              "column_matrix": A.cols == 1, "zero": A.is_zero_matrix}
    if square:
        n = A.rows
        diagonal = A.is_diagonal()
        result.update({
            "symmetric": A == A.T, "skew_symmetric": A == -A.T, "diagonal": diagonal,
            "scalar": diagonal and len({A[i, i] for i in range(n)}) == 1,
            "identity": A == sp.eye(n), "upper_triangular": A.is_upper, "lower_triangular": A.is_lower,
            "orthogonal": sp.simplify(A * A.T - sp.eye(n)).is_zero_matrix,
            "singular": sp.simplify(A.det()) == 0, "trace": str(A.trace()),
        })
    return result


@operation("high", "Matrices and determinants", "solve_linear_system([[2, 1], [1, -1]], [5, 1], 'cramer')")
@time_limited()
def solve_linear_system(coefficients, constants, method="matrix"):
    """
    Solve a system of linear equations AX = B.

    Inputs:
        coefficients (list[list]): The coefficient matrix A (square), e.g. for
                                   2x + y = 5 and x − y = 1: [[2, 1], [1, -1]].
        constants (list):          The right-hand sides B, e.g. [5, 1].
        method (str):              "matrix" (X = A⁻¹B, default) or "cramer"
                                   (Cramer's rule, shows each determinant).

    Returns:
        dict: {"solution": [{"exact": "2", "decimal": 2.0}, ...], "method": str,
               "determinant": {...}, "working": [...] (Cramer's rule)}

    Raises:
        ToolboxError: If the system has no unique solution (det = 0).
    """
    sp = sympy()
    A = to_matrix(coefficients, "coefficients")
    B = to_vector(constants, "constants")
    if not A.is_square or A.rows != B.rows:
        raise ToolboxError("The coefficient matrix must be square and match the number of constants.")
    det = sp.simplify(A.det())
    if det == 0:
        rank_a = A.rank()
        rank_ab = A.row_join(B).rank()
        kind = "infinitely many solutions" if rank_a == rank_ab else "no solution"
        raise ToolboxError(f"The determinant is 0, so there is no unique solution ({kind}).")
    if method == "cramer":
        working, values = [], []
        for j in range(A.cols):
            Aj = A.copy()
            Aj[:, j] = B
            dj = sp.simplify(Aj.det())
            values.append(sp.simplify(dj / det))
            working.append(f"x{j + 1} = D{j + 1}/D = {dj}/{det} = {values[-1]}")
        return {"solution": [brief(v) for v in values], "method": "Cramer's rule", "determinant": brief(det),
                "working": working}
    if method != "matrix":
        raise ToolboxError("'method' must be 'matrix' or 'cramer'.")
    X = A.inv() * B
    return {"solution": [brief(sp.simplify(v)) for v in X], "method": "X = A⁻¹B", "determinant": brief(det)}


# ===========================================================================
# UNIVERSITY: row reduction, vector spaces, eigenvalues, diagonalisation,
# inner products, decompositions
# ===========================================================================

def _vectors(vectors, name="vectors"):
    """
    Check a list of vectors of equal length.

    Inputs:
        vectors (list[list]): e.g. [[1, 0, 1], [0, 1, 1]].
        name (str):           Name for error messages.

    Returns:
        list[sympy.Matrix]: Column vectors.
    """
    if not isinstance(vectors, (list, tuple)) or not 1 <= len(vectors) <= MAX_SIZE:
        raise ToolboxError(f"'{name}' must be a list of 1 to {MAX_SIZE} vectors.")
    result = [to_vector(v, f"{name}[{i}]") for i, v in enumerate(vectors)]
    if len({v.rows for v in result}) != 1:
        raise ToolboxError("All vectors must have the same number of components.")
    return result


@operation("university", "Linear algebra: vector spaces", "row_reduce([[1, 2, 3], [4, 5, 6], [7, 8, 9]])")
@time_limited()
def row_reduce(a):
    """
    Reduced row echelon form (RREF), rank, nullity, pivot columns, and bases
    for the column space, row space and null space.

    Inputs:
        a (list[list]): The matrix.

    Returns:
        dict: {"rref": matrix_result(), "rank": 2, "nullity": 1, "pivot_columns": [0, 1],
               "column_space_basis": [[...]], "row_space_basis": [[...]],
               "null_space_basis": [[...]]}
    """
    A = to_matrix(a, "a")
    rref, pivots = A.rref()
    return {"rref": matrix_result(rref), "rank": len(pivots), "nullity": A.cols - len(pivots),
            "pivot_columns": list(pivots),
            "column_space_basis": [_vector_list(v) for v in A.columnspace()],
            "row_space_basis": [_vector_list(v.T) for v in A.rowspace()],
            "null_space_basis": [_vector_list(v) for v in A.nullspace()]}


@operation("university", "Linear algebra: vector spaces", "linear_independence([[1, 2, 3], [2, 4, 6], [0, 1, 1]])")
def linear_independence(vectors):
    """
    Check whether vectors are linearly independent; if not, show a
    dependence relation c₁v₁ + c₂v₂ + ... = 0.

    Inputs:
        vectors (list[list]): The vectors.

    Returns:
        dict: {"independent": False, "rank": 2, "dimension_of_span": 2,
               "dependence_coefficients": ["-2", "1", "0"] | None, "forms_basis_of_space": bool}
    """
    vs = _vectors(vectors)
    M = sympy().Matrix.hstack(*vs)
    rank = M.rank()
    null = M.nullspace()
    return {"independent": rank == len(vs), "rank": rank, "dimension_of_span": rank,
            "dependence_coefficients": _vector_list(null[0]) if null else None,
            "forms_basis_of_space": rank == len(vs) == vs[0].rows}


@operation("university", "Linear algebra: eigenvalues", "eigen_analysis([[2, 1], [1, 2]])")
@time_limited(20)
def eigen_analysis(a):
    """
    Eigenvalues (with algebraic and geometric multiplicity), eigenvectors,
    characteristic polynomial, trace and determinant of a square matrix.

    Inputs:
        a (list[list]): Square matrix (exact work up to 12×12; eigenvalues of
                        large matrices may only be available numerically).

    Returns:
        dict: {"characteristic_polynomial": "λ^2 - 4λ + 3",
               "eigenvalues": [{"value": {"exact": "1", ...}, "algebraic_multiplicity": 1,
                                "geometric_multiplicity": 1, "eigenvectors": [["-1", "1"]]}, ...],
               "trace": "4", "determinant": "3"}
    """
    sp = sympy()
    A = to_matrix(a, "a")
    if not A.is_square:
        raise ToolboxError("Eigenvalues need a square matrix.")
    lam = sp.Symbol("λ")
    result = []
    for value, multiplicity, vectors in A.eigenvects():
        result.append({"value": brief(sp.simplify(value)), "algebraic_multiplicity": int(multiplicity),
                       "geometric_multiplicity": len(vectors),
                       "eigenvectors": [_vector_list(v) for v in vectors]})
    return {"characteristic_polynomial": pretty(A.charpoly(lam).as_expr()), "eigenvalues": result,
            "trace": str(A.trace()), "determinant": str(sp.simplify(A.det()))}


@operation("university", "Linear algebra: eigenvalues", "diagonalise([[4, 1], [2, 3]])")
@time_limited(20)
def diagonalise(a):
    """
    Diagonalise a square matrix: find P and D (diagonal) with A = P·D·P⁻¹.
    If A is not diagonalisable, its Jordan form is given instead.

    Inputs:
        a (list[list]): Square matrix.

    Returns:
        dict: {"diagonalisable": True, "P": matrix_result(), "D": matrix_result(),
               "check": "A = P D P⁻¹ verified"} or, if not diagonalisable,
              {"diagonalisable": False, "jordan_form": matrix_result(), "P": matrix_result()}
    """
    sp = sympy()
    A = to_matrix(a, "a")
    if not A.is_square:
        raise ToolboxError("Only square matrices can be diagonalised.")
    if A.is_diagonalizable():
        P, D = A.diagonalize()
        verified = sp.simplify(P * D * P.inv() - A).is_zero_matrix
        return {"diagonalisable": True, "P": matrix_result(P), "D": matrix_result(D),
                "check": "A = P D P⁻¹ verified" if verified else "check failed"}
    P, J = A.jordan_form()
    return {"diagonalisable": False, "jordan_form": matrix_result(J), "P": matrix_result(P),
            "note": "Not diagonalisable (too few independent eigenvectors); A = P J P⁻¹ with J the Jordan form."}


@operation("university", "Linear algebra: inner product spaces", "gram_schmidt([[1, 1, 0], [1, 0, 1], [0, 1, 1]])")
@time_limited()
def gram_schmidt(vectors, normalise=True):
    """
    Gram–Schmidt process: turn linearly independent vectors into an
    orthogonal (or orthonormal) basis of the same span.

    Inputs:
        vectors (list[list]): Linearly independent vectors.
        normalise (bool):     True (default) for unit vectors (orthonormal).

    Returns:
        dict: {"basis": [["sqrt(2)/2", "sqrt(2)/2", "0"], ...], "orthonormal": True}
    """
    sp = sympy()
    vs = _vectors(vectors)
    if sp.Matrix.hstack(*vs).rank() < len(vs):
        raise ToolboxError("The vectors are linearly dependent; Gram–Schmidt needs independent vectors.")
    basis = sp.GramSchmidt(vs, bool(normalise))
    return {"basis": [[str(sp.radsimp(sp.simplify(x))) for x in v] for v in basis], "orthonormal": bool(normalise)}


@operation("university", "Linear algebra: inner product spaces", "orthogonal_projection([1, 2, 3], [[1, 0, 0], [0, 1, 0]])")
@time_limited()
def orthogonal_projection(vector, subspace_basis):
    """
    Orthogonal projection of a vector onto the subspace spanned by some
    vectors, and the perpendicular component (the closest point and the error).

    Inputs:
        vector (list):              The vector to project.
        subspace_basis (list[list]): Vectors spanning the subspace.

    Returns:
        dict: {"projection": ["1", "2", "0"], "perpendicular_component": ["0", "0", "3"],
               "distance_to_subspace": {...}}
    """
    sp = sympy()
    v = to_vector(vector, "vector")
    basis = _vectors(subspace_basis, "subspace_basis")
    if basis[0].rows != v.rows:
        raise ToolboxError("The vector and the subspace vectors must have the same size.")
    A = sp.Matrix.hstack(*basis)
    cols = A.columnspace()
    A = sp.Matrix.hstack(*cols)
    projection = A * (A.T * A).inv() * A.T * v
    perpendicular = v - projection
    return {"projection": _vector_list(projection), "perpendicular_component": _vector_list(perpendicular),
            "distance_to_subspace": brief(sp.sqrt(sp.simplify(perpendicular.dot(perpendicular))))}


@operation("university", "Linear algebra: vector spaces", "change_of_basis([3, 5], [[1, 1], [1, -1]])")
def change_of_basis(vector, basis):
    """
    Coordinates of a vector relative to another basis: solve
    c₁b₁ + c₂b₂ + ... = v.

    Inputs:
        vector (list):      The vector in standard coordinates.
        basis (list[list]): The new basis vectors (must be a basis).

    Returns:
        dict: {"coordinates": ["4", "-1"], "change_of_basis_matrix": matrix_result()}
    """
    sp = sympy()
    v = to_vector(vector, "vector")
    B = sp.Matrix.hstack(*_vectors(basis, "basis"))
    if not B.is_square or B.rows != v.rows or B.det() == 0:
        raise ToolboxError("'basis' must contain n linearly independent vectors of size n.")
    return {"coordinates": _vector_list(B.inv() * v), "change_of_basis_matrix": matrix_result(B.inv())}


@operation("university", "Linear algebra: decompositions", "lu_decomposition([[2, 1, 1], [4, -6, 0], [-2, 7, 2]])")
@time_limited()
def lu_decomposition(a):
    """
    LU decomposition A = P·L·U (L lower triangular with 1s on the diagonal,
    U upper triangular, P a permutation matrix when row swaps are needed).

    Inputs:
        a (list[list]): Square matrix.

    Returns:
        dict: {"L": matrix_result(), "U": matrix_result(), "P": matrix_result(),
               "row_swaps": [...]}
    """
    sp = sympy()
    A = to_matrix(a, "a")
    if not A.is_square:
        raise ToolboxError("LU decomposition needs a square matrix.")
    L, U, swaps = A.LUdecomposition()
    P = sp.eye(A.rows)
    for i, j in swaps:
        P.row_swap(i, j)
    return {"L": matrix_result(L), "U": matrix_result(U), "P": matrix_result(P.T), "row_swaps": [list(s) for s in swaps]}


@operation("university", "Linear algebra: decompositions", "qr_decomposition([[1, 1], [1, -1], [0, 1]])")
@time_limited()
def qr_decomposition(a):
    """
    QR decomposition A = Q·R (Q with orthonormal columns, R upper triangular).

    Inputs:
        a (list[list]): Matrix with linearly independent columns.

    Returns:
        dict: {"Q": matrix_result(), "R": matrix_result()}
    """
    A = to_matrix(a, "a")
    if A.rank() < A.cols:
        raise ToolboxError("QR decomposition needs linearly independent columns.")
    Q, R = A.QRdecomposition()
    return {"Q": matrix_result(Q), "R": matrix_result(R)}


@operation("university", "Linear algebra: decompositions", "cholesky_decomposition([[4, 2], [2, 3]])")
@time_limited()
def cholesky_decomposition(a):
    """
    Cholesky decomposition A = L·Lᵀ of a symmetric positive-definite matrix.

    Inputs:
        a (list[list]): Symmetric positive-definite matrix.

    Returns:
        dict: {"L": matrix_result()}
    """
    A = to_matrix(a, "a")
    if not A.is_square or A != A.T:
        raise ToolboxError("Cholesky decomposition needs a symmetric matrix.")
    if not A.is_positive_definite:
        raise ToolboxError("Cholesky decomposition needs a positive-definite matrix.")
    return {"L": matrix_result(A.cholesky())}


@operation("university", "Linear algebra: decompositions", "singular_value_decomposition([[3, 2, 2], [2, 3, -2]])")
def singular_value_decomposition(a):
    """
    Singular value decomposition A = U·Σ·Vᵀ (numeric, with NumPy). The
    singular values measure how much A stretches space in each direction.

    Inputs:
        a (list[list]): Any matrix (numbers only).

    Returns:
        dict: {"singular_values": [5.0, 3.0], "U": [[...]], "Vt": [[...]], "rank": 2,
               "condition_number": 1.667}
    """
    import numpy as np
    A = to_matrix(a, "a")
    M = np.array(A.evalf(), dtype=float)
    U, s, Vt = np.linalg.svd(M)
    rank = int(np.sum(s > 1e-10))
    return {"singular_values": [clean(float(v), 10) for v in s],
            "U": [[clean(float(v), 10) for v in row] for row in U],
            "Vt": [[clean(float(v), 10) for v in row] for row in Vt], "rank": rank,
            "condition_number": clean(float(s[0] / s[-1]), 10) if s[-1] > 1e-12 else "infinite (singular)"}


@operation("university", "Linear algebra: eigenvalues", "matrix_definiteness([[2, -1], [-1, 2]])")
def matrix_definiteness(a):
    """
    Whether a symmetric matrix is positive/negative definite, semidefinite
    or indefinite (from the signs of its eigenvalues).

    Inputs:
        a (list[list]): Symmetric square matrix.

    Returns:
        dict: {"definiteness": "positive definite", "eigenvalues": [1.0, 3.0]}
    """
    import numpy as np
    A = to_matrix(a, "a")
    if not A.is_square or A != A.T:
        raise ToolboxError("Definiteness is defined here for symmetric matrices.")
    values = np.linalg.eigvalsh(np.array(A.evalf(), dtype=float))
    tol = 1e-10
    if np.all(values > tol):
        kind = "positive definite"
    elif np.all(values < -tol):
        kind = "negative definite"
    elif np.all(values >= -tol):
        kind = "positive semidefinite"
    elif np.all(values <= tol):
        kind = "negative semidefinite"
    else:
        kind = "indefinite"
    return {"definiteness": kind, "eigenvalues": [clean(float(v), 10) for v in values]}
