"""Systems of linear equations on languages, solved with Arden's lemma."""

from typing import List, Sequence

from .regex import EMPTY, Empty, Regex, concat, star, union


def arden(a: Regex, b: Regex) -> Regex:
    """Least solution of the equation ``X = A X | B``, which is ``A* B``.

    (Arden's lemma. When ε is not in A the solution is unique; otherwise
    ``A* B`` is the smallest one.)

    Complexity
    ----------
    O(size of A and B).

    References
    ----------
    Arden (1961); Hopcroft, Motwani & Ullman.
    """
    return concat(star(a), b)


def solve_system(coefficients: Sequence[Sequence[Regex]], constants: Sequence[Regex]) -> tuple:
    """Least solution of ``X_i = U_j (C[i][j] X_j)  |  B[i]`` for every i.

    Gauss-Jordan elimination where the division is Arden's lemma: for each
    unknown X_i we (1) isolate it, ``X_i = loop X_i | rest`` becomes
    ``X_i = loop* rest``, then (2) replace it in every other equation.
    At the end every equation reads ``X_i = B[i]``.

    Parameters
    ----------
    coefficients : square matrix of Regex (``EMPTY`` where there is no term)
    constants : list of Regex

    Complexity
    ----------
    O(n^3) operations on expressions (n unknowns).
    """
    size = len(constants)
    if len(coefficients) != size or any(len(row) != size for row in coefficients):
        raise ValueError("the coefficient matrix must be square, like the constants")
    matrix: List[List[Regex]] = [list(row) for row in coefficients]
    rhs: List[Regex] = list(constants)
    for i in range(size):
        looped = star(matrix[i][i])
        rhs[i] = concat(looped, rhs[i])                       # Arden's lemma
        for j in range(size):
            if j != i:
                matrix[i][j] = concat(looped, matrix[i][j])
        matrix[i][i] = EMPTY
        for k in range(size):                                 # replace X_i elsewhere
            if k == i or isinstance(matrix[k][i], Empty):
                continue
            factor = matrix[k][i]
            rhs[k] = union(rhs[k], concat(factor, rhs[i]))
            for j in range(size):
                if j != i:
                    matrix[k][j] = union(matrix[k][j], concat(factor, matrix[i][j]))
            matrix[k][i] = EMPTY
    return tuple(rhs)
