"""Exact rational functions of ``s`` for the ``solve`` option (no SymPy, no NumPy).

``Poly`` and ``Rat`` use ``fractions.Fraction`` coefficients, so ``1000/(s + 1000)`` is exact.
``parse_rat`` reads ``(2 s + 1)/(s^2 + 2 s + 1)``; ``solve_linear`` does Gaussian elimination over
rational functions, which is all a small circuit or block diagram needs.
"""

from __future__ import annotations

import cmath
import re
from collections.abc import Mapping
from fractions import Fraction

from .envelope import EngDiagError


def frac(x: float | int | str | Fraction) -> Fraction:
    """A Fraction from a float without binary noise (``1.0000000000000001e-07`` -> ``1/10**7``)."""
    if isinstance(x, (Fraction, int)):
        return Fraction(x)
    if isinstance(x, str):
        return Fraction(x)
    return Fraction(f"{x:.12g}")


class Poly:
    """A polynomial in ``s``; ``c[k]`` is the coefficient of ``s**k``."""

    __slots__ = ("c",)

    def __init__(self, coeffs: list[Fraction] | tuple[Fraction, ...] = ()) -> None:
        c = [Fraction(v) for v in coeffs]
        while c and c[-1] == 0:
            c.pop()
        self.c = c

    @property
    def degree(self) -> int:
        return len(self.c) - 1

    def is_zero(self) -> bool:
        return not self.c

    def lead(self) -> Fraction:
        return self.c[-1] if self.c else Fraction(0)

    def __add__(self, other: Poly) -> Poly:
        n = max(len(self.c), len(other.c))
        a = self.c + [Fraction(0)] * (n - len(self.c))
        b = other.c + [Fraction(0)] * (n - len(other.c))
        return Poly([x + y for x, y in zip(a, b, strict=False)])

    def __neg__(self) -> Poly:
        return Poly([-x for x in self.c])

    def __sub__(self, other: Poly) -> Poly:
        return self + (-other)

    def __mul__(self, other: Poly) -> Poly:
        if not self.c or not other.c:
            return Poly()
        out = [Fraction(0)] * (len(self.c) + len(other.c) - 1)
        for i, x in enumerate(self.c):
            for j, y in enumerate(other.c):
                out[i + j] += x * y
        return Poly(out)

    def scale(self, k: Fraction) -> Poly:
        return Poly([x * k for x in self.c])

    def divmod(self, other: Poly) -> tuple[Poly, Poly]:
        if other.is_zero():
            raise ZeroDivisionError("division by the zero polynomial")
        rem = list(self.c)
        quo = [Fraction(0)] * max(0, len(rem) - len(other.c) + 1)
        while len(rem) >= len(other.c) and rem:
            k = len(rem) - len(other.c)
            q = rem[-1] / other.c[-1]
            quo[k] = q
            for i, y in enumerate(other.c):
                rem[i + k] -= q * y
            rem.pop()
            while rem and rem[-1] == 0:
                rem.pop()
        return Poly(quo), Poly(rem)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Poly) and self.c == other.c

    def __hash__(self) -> int:
        return hash(tuple(self.c))

    def __call__(self, x: complex) -> complex:
        acc = 0j
        for coeff in reversed(self.c):
            acc = acc * x + float(coeff)
        return acc

    def __str__(self) -> str:
        return poly_text(self)


def gcd(a: Poly, b: Poly) -> Poly:
    """Monic greatest common divisor."""
    while not b.is_zero():
        a, b = b, a.divmod(b)[1]
    return a.scale(1 / a.lead()) if not a.is_zero() else Poly([Fraction(1)])


def _num_text(v: Fraction) -> str:
    if v.denominator == 1:
        return str(v.numerator)
    text = f"{float(v):.6g}"
    return text.replace("e+0", "e").replace("e-0", "e-")


def poly_text(p: Poly, var: str = "s") -> str:
    """``2 s^2 + 3 s - 1`` (highest power first)."""
    if p.is_zero():
        return "0"
    terms: list[str] = []
    for k in range(p.degree, -1, -1):
        v = p.c[k]
        if v == 0:
            continue
        mag = abs(v)
        base = var if k == 1 else f"{var}^{k}" if k > 1 else ""
        coeff = "" if (mag == 1 and base) else _num_text(mag)
        body = f"{coeff} {base}".strip() if coeff and base else (coeff or base)
        sign = "-" if v < 0 else "+"
        terms.append((sign, body))  # type: ignore[arg-type]
    first_sign, first_body = terms[0]  # type: ignore[misc]
    out = ("-" if first_sign == "-" else "") + first_body
    for sign, body in terms[1:]:  # type: ignore[misc]
        out += f" {sign} {body}"
    return out


class Rat:
    """A rational function ``num/den`` in lowest terms with a monic denominator."""

    __slots__ = ("num", "den")

    def __init__(self, num: Poly, den: Poly | None = None) -> None:
        den = den if den is not None else Poly([Fraction(1)])
        if den.is_zero():
            raise ZeroDivisionError("the denominator is zero")
        if num.is_zero():
            self.num, self.den = Poly(), Poly([Fraction(1)])
            return
        g = gcd(num, den)
        if g.degree > 0:
            num, den = num.divmod(g)[0], den.divmod(g)[0]
        k = den.lead()
        self.num, self.den = num.scale(1 / k), den.scale(1 / k)

    @classmethod
    def const(cls, value: Fraction | int | float) -> Rat:
        return cls(Poly([frac(value)]))

    @classmethod
    def s(cls) -> Rat:
        return cls(Poly([Fraction(0), Fraction(1)]))

    def is_zero(self) -> bool:
        return self.num.is_zero()

    def __add__(self, o: Rat) -> Rat:
        return Rat(self.num * o.den + o.num * self.den, self.den * o.den)

    def __neg__(self) -> Rat:
        return Rat(-self.num, self.den)

    def __sub__(self, o: Rat) -> Rat:
        return self + (-o)

    def __mul__(self, o: Rat) -> Rat:
        return Rat(self.num * o.num, self.den * o.den)

    def __truediv__(self, o: Rat) -> Rat:
        if o.is_zero():
            raise ZeroDivisionError("division by zero")
        return Rat(self.num * o.den, self.den * o.num)

    def __pow__(self, n: int) -> Rat:
        out = Rat.const(1)
        base = self if n >= 0 else Rat(self.den, self.num)
        for _ in range(abs(n)):
            out = out * base
        return out

    def __call__(self, x: complex) -> complex:
        return self.num(x) / self.den(x)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Rat) and self.num == other.num and self.den == other.den

    def __hash__(self) -> int:
        return hash((self.num, self.den))

    def __str__(self) -> str:
        return rat_text(self)

    def poles(self) -> list[complex]:
        return roots(self.den)

    def zeros(self) -> list[complex]:
        return roots(self.num)

    def dc_gain(self) -> float | None:
        d0 = self.den.c[0] if self.den.c else Fraction(0)
        if d0 == 0:
            return None
        n0 = self.num.c[0] if self.num.c else Fraction(0)
        return float(n0 / d0)


def rat_text(r: Rat, var: str = "s") -> str:
    if r.den.degree == 0:
        if r.num.degree <= 0:  # a constant: exact, as 3/4 rather than 0.75
            return str(r.num.c[0]) if r.num.c else "0"
        return poly_text(r.num, var)

    def wrap(p: Poly) -> str:
        text = poly_text(p, var)
        terms = sum(1 for v in p.c if v != 0)
        return f"({text})" if terms > 1 or text.startswith("-") else text

    return f"{wrap(r.num)}/{wrap(r.den)}"


def roots(p: Poly) -> list[complex]:
    """Roots of a polynomial (closed form up to degree 2, Durand-Kerner above)."""
    if p.degree < 1:
        return []
    c = [float(x) for x in p.c]
    if p.degree == 1:
        return [complex(-c[0] / c[1])]
    if p.degree == 2:
        a, b, cc = c[2], c[1], c[0]
        d = cmath.sqrt(b * b - 4 * a * cc)
        return [(-b + d) / (2 * a), (-b - d) / (2 * a)]
    n = p.degree
    mon = [x / c[-1] for x in c]
    bound = 1 + max(abs(x) for x in mon[:-1])
    z = [complex(bound * 0.6, 0) * cmath.exp(2j * cmath.pi * (k + 0.25) / n) for k in range(n)]
    for _ in range(300):
        moved = 0.0
        for i in range(n):
            val = sum(mon[k] * z[i] ** k for k in range(n)) + z[i] ** n
            den = 1 + 0j
            for j in range(n):
                if j != i:
                    den *= z[i] - z[j]
            if abs(den) < 1e-300:
                den = 1e-300
            step = val / den
            z[i] -= step
            moved = max(moved, abs(step))
        if moved < 1e-12:
            break
    return [complex(round(v.real, 9), round(v.imag, 9)) for v in z]


def format_root(z: complex) -> str:
    def part(v: float) -> str:
        return f"{v:.4g}".replace("e+0", "e").replace("e-0", "e-")

    if abs(z.imag) < 1e-9 * max(1.0, abs(z.real)):
        return part(z.real)
    sign = "-" if z.imag < 0 else "+"
    return f"{part(z.real)} {sign} {part(abs(z.imag))}j"


# --- parsing ---------------------------------------------------------------------------------

_TOKEN = re.compile(
    r"\s*(\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?|[A-Za-z_]\w*|[-+*/^(),])"
)
FUNCTIONS = ("feedback", "series", "parallel")


def parse_rat(text: str, variable: str = "s", names: Mapping[str, Rat] | None = None) -> Rat:
    """Read a transfer function such as ``(2 s + 1)/(s^2 + 2 s + 1)`` (only ``s`` and numbers).

    With *names* (systems defined earlier) it also reads ``G*H``, ``feedback(G, H)`` (negative
    feedback, ``H`` defaults to 1), ``series(G, H)`` and ``parallel(G, H)``.
    """
    tokens: list[str] = []
    pos = 0
    text = text.strip()
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m:
            raise EngDiagError(f"cannot read {text!r} as a transfer function (at {text[pos:]!r})")
        tokens.append(m.group(1))
        pos = m.end()
    parser = _RatParser(tokens, variable, text, names or {})
    result = parser.expr()
    if parser.i != len(tokens):
        raise EngDiagError(f"unexpected {tokens[parser.i]!r} in transfer function {text!r}")
    return result


class _RatParser:
    def __init__(
        self, tokens: list[str], variable: str, text: str, names: Mapping[str, Rat]
    ) -> None:
        self.t, self.i, self.var, self.text, self.names = tokens, 0, variable, text, names

    def call(self, name: str) -> Rat:
        """``feedback(G, H)``, ``series(G, H)``, ``parallel(G, H)`` with the ``(`` already seen."""
        args = [self.expr()]
        while self.peek() == ",":
            self.i += 1
            args.append(self.expr())
        if self.peek() != ")":
            raise EngDiagError(f"missing ) after {name}( in {self.text!r}")
        self.i += 1
        if not 1 <= len(args) <= 2:
            raise EngDiagError(f"{name}() takes one or two systems, got {len(args)}")
        a, b = args[0], (args[1] if len(args) == 2 else Rat.const(1))
        try:
            if name == "feedback":
                return a / (Rat.const(1) + a * b)
            return a * b if name == "series" else a + b
        except ZeroDivisionError:
            raise EngDiagError(f"division by zero in {name}() of {self.text!r}") from None

    def peek(self) -> str | None:
        return self.t[self.i] if self.i < len(self.t) else None

    def expr(self) -> Rat:
        left = self.term()
        while self.peek() in ("+", "-"):
            op = self.t[self.i]
            self.i += 1
            right = self.term()
            left = left + right if op == "+" else left - right
        return left

    def term(self) -> Rat:
        left = self.unary()
        while True:
            nxt = self.peek()
            if nxt in ("*", "/"):
                self.i += 1
                right = self.unary()
                try:
                    left = left * right if nxt == "*" else left / right
                except ZeroDivisionError:
                    raise EngDiagError(f"division by zero in {self.text!r}") from None
            elif nxt is not None and (nxt == "(" or nxt[0].isalnum() or nxt[0] in "._"):
                left = left * self.unary()  # implicit product: "2 s", "s (s + 2)"
            else:
                return left

    def unary(self) -> Rat:
        if self.peek() == "-":
            self.i += 1
            return -self.unary()
        if self.peek() == "+":
            self.i += 1
            return self.unary()
        return self.power()

    def power(self) -> Rat:
        base = self.atom()
        if self.peek() == "^":
            self.i += 1
            neg = self.peek() == "-"
            if neg:
                self.i += 1
            tok = self.peek()
            if tok is None or not tok.isdigit():
                raise EngDiagError(f"the exponent in {self.text!r} must be a whole number")
            self.i += 1
            n = int(tok)
            if n > 40:
                raise EngDiagError("exponent too large in a transfer function")
            try:
                return base ** (-n if neg else n)
            except ZeroDivisionError:
                raise EngDiagError(f"division by zero in {self.text!r}") from None
        return base

    def atom(self) -> Rat:
        tok = self.peek()
        if tok is None:
            raise EngDiagError(f"incomplete transfer function {self.text!r}")
        self.i += 1
        if tok == "(":
            inner = self.expr()
            if self.peek() != ")":
                raise EngDiagError(f"missing ) in transfer function {self.text!r}")
            self.i += 1
            return inner
        if tok == self.var:
            return Rat.s()
        if tok[0].isdigit() or tok[0] == ".":
            return Rat.const(Fraction(tok))
        if tok in FUNCTIONS and self.names is not None and self.peek() == "(":
            self.i += 1
            return self.call(tok)
        if tok in self.names:
            return self.names[tok]
        known = f", or a system defined above ({', '.join(self.names)})" if self.names else ""
        raise EngDiagError(
            f"unknown name {tok!r} in transfer function {self.text!r}: only numbers and "
            f"`{self.var}` are allowed{known}"
        )


def solve_linear(matrix: list[list[Rat]], rhs: list[Rat]) -> list[Rat]:
    """Solve ``matrix @ x = rhs`` over rational functions (Gaussian elimination, pivoting)."""
    n = len(rhs)
    a = [list(row) + [rhs[i]] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = next((r for r in range(col, n) if not a[r][col].is_zero()), None)
        if pivot is None:
            raise EngDiagError("the equations are singular (a floating node or a loop of sources?)")
        a[col], a[pivot] = a[pivot], a[col]
        inv = Rat.const(1) / a[col][col]
        a[col] = [v * inv for v in a[col]]
        for r in range(n):
            if r != col and not a[r][col].is_zero():
                k = a[r][col]
                a[r] = [x - k * y for x, y in zip(a[r], a[col], strict=False)]
    return [a[i][n] for i in range(n)]
