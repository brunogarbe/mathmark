"""Quantities with units for EngDiag: ``4.7uF``, ``10 kN``, ``-5 kN/m``, ``8e-6 m^4``.

A quantity is a number, an optional SI prefix and an optional unit. Units carry a dimension, so a
force where a length is expected is an error. Bare numbers take the default unit of the place they
are written (ohms for a resistor, metres for a length). Everything is parsed, never evaluated.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass


class UnitError(ValueError):
    """A quantity that cannot be read, or has the wrong dimension."""


# Dimension vector: (metre, kilogram, second, ampere, kelvin, radian)
Dim = tuple[int, int, int, int, int, int]


def _d(m=0, kg=0, s=0, a=0, k=0, rad=0) -> Dim:
    return (m, kg, s, a, k, rad)


#: unit symbol -> (factor to SI, dimension)
UNITS: dict[str, tuple[float, Dim]] = {
    "": (1.0, _d()),
    "m": (1.0, _d(m=1)),
    "g": (1e-3, _d(kg=1)),
    "kg": (1.0, _d(kg=1)),
    "s": (1.0, _d(s=1)),
    "min": (60.0, _d(s=1)),
    "h": (3600.0, _d(s=1)),
    "A": (1.0, _d(a=1)),
    "K": (1.0, _d(k=1)),
    "rad": (1.0, _d(rad=1)),
    "deg": (math.pi / 180, _d(rad=1)),
    "N": (1.0, _d(m=1, kg=1, s=-2)),
    "Pa": (1.0, _d(m=-1, kg=1, s=-2)),
    "J": (1.0, _d(m=2, kg=1, s=-2)),
    "W": (1.0, _d(m=2, kg=1, s=-3)),
    "V": (1.0, _d(m=2, kg=1, s=-3, a=-1)),
    "Ω": (1.0, _d(m=2, kg=1, s=-3, a=-2)),
    "ohm": (1.0, _d(m=2, kg=1, s=-3, a=-2)),
    "F": (1.0, _d(m=-2, kg=-1, s=4, a=2)),
    "H": (1.0, _d(m=2, kg=1, s=-2, a=-2)),
    "Hz": (1.0, _d(s=-1)),
    "C": (1.0, _d(s=1, a=1)),
    "dB": (1.0, _d()),
    "ft": (0.3048, _d(m=1)),
    "in": (0.0254, _d(m=1)),
    "lb": (0.45359237, _d(kg=1)),
    "lbf": (4.4482216152605, _d(m=1, kg=1, s=-2)),
}

PREFIXES: dict[str, float] = {
    "T": 1e12,
    "G": 1e9,
    "M": 1e6,
    "k": 1e3,
    "c": 1e-2,
    "m": 1e-3,
    "u": 1e-6,
    "µ": 1e-6,
    "μ": 1e-6,
    "n": 1e-9,
    "p": 1e-12,
    "f": 1e-15,
}

#: Dimension names accepted by :func:`quantity` and an example of each (for error messages).
DIMENSIONS: dict[str, tuple[Dim, str, str]] = {
    "number": (_d(), "2.5", ""),
    "length": (_d(m=1), "2m or 50mm", "m"),
    "mass": (_d(kg=1), "3kg", "kg"),
    "time": (_d(s=1), "2s or 10ms", "s"),
    "force": (_d(m=1, kg=1, s=-2), "10kN", "N"),
    "angle": (_d(rad=1), "30deg", "deg"),
    "voltage": (_d(m=2, kg=1, s=-3, a=-1), "5V", "V"),
    "current": (_d(a=1), "2mA", "A"),
    "resistance": (_d(m=2, kg=1, s=-3, a=-2), "10k or 4.7kΩ", "Ω"),
    "capacitance": (_d(m=-2, kg=-1, s=4, a=2), "100n or 4.7uF", "F"),
    "inductance": (_d(m=2, kg=1, s=-2, a=-2), "10mH", "H"),
    "frequency": (_d(s=-1), "2.4GHz", "Hz"),
    "torque": (_d(m=2, kg=1, s=-2), "20N*m", "N*m"),
    "stiffness": (_d(kg=1, s=-2), "16kN/m", "N/m"),
    "damping": (_d(kg=1, s=-1), "1kN*s/m", "N*s/m"),
    "inertia": (_d(m=2, kg=1), "0.5kg*m^2", "kg*m^2"),
    "line load": (_d(kg=1, s=-2), "5kN/m", "N/m"),
    "pressure": (_d(m=-1, kg=1, s=-2), "200GPa", "Pa"),
    "area": (_d(m=2), "2e-3 m^2", "m^2"),
    "second moment": (_d(m=4), "8e-6 m^4", "m^4"),
}

_NUMBER = re.compile(r"^\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*(.*?)\s*$")
_FACTOR = re.compile(r"^([^\^]+?)(?:\^\s*([+-]?\d+))?$")
_SUPERSCRIPT = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


@dataclass(frozen=True)
class Quantity:
    """A parsed quantity: ``value`` in SI units, its dimension and a tidy label."""

    value: float
    dim: Dim
    text: str

    def __str__(self) -> str:
        return self.text

    def to(self, factor_unit: str) -> float:
        """The value expressed in another unit of the same dimension (``q.to("mm")``)."""
        scale, dim = _unit(factor_unit)
        if dim != self.dim:
            raise UnitError(f"cannot convert {self.text} to {factor_unit}")
        return self.value / scale


def _unit(symbol: str) -> tuple[float, Dim]:
    """Factor and dimension of a prefixed unit symbol such as ``kN`` or ``mm``."""
    if symbol in UNITS:
        return UNITS[symbol]
    if len(symbol) > 1 and symbol[0] in PREFIXES and symbol[1:] in UNITS:
        scale, dim = UNITS[symbol[1:]]
        return PREFIXES[symbol[0]] * scale, dim
    raise UnitError(f"unknown unit {symbol!r}")


def _compound(expr: str) -> tuple[float, Dim]:
    """Factor and dimension of ``kN*s/m``, ``m^4`` or ``rad/s``."""
    scale, dim = 1.0, list(_d())
    sign = 1
    tokens = re.split(r"([*/·])", expr.replace(" ", ""))
    for token in tokens:
        if token in ("*", "·"):
            sign = 1
            continue
        if token == "/":
            sign = -1
            continue
        if not token:
            continue
        m = _FACTOR.match(token)
        if not m:
            raise UnitError(f"cannot read the unit {expr!r}")
        power = int(m.group(2) or 1) * sign
        factor, fdim = _unit(m.group(1))
        scale *= factor**power
        dim = [a + b * power for a, b in zip(dim, fdim, strict=False)]
    return scale, tuple(dim)  # type: ignore[return-value]


def pretty_unit(expr: str) -> str:
    """Typographic unit text: ``uF`` -> ``µF``, ``N*m`` -> ``N·m``, ``m^4`` -> ``m⁴``."""
    out = expr.replace("*", "·").replace("ohm", "Ω")
    out = re.sub(r"\^(-?\d+)", lambda m: m.group(1).translate(_SUPERSCRIPT), out)
    out = re.sub(r"(^|[·/])u(?=[A-Za-zΩ])", lambda m: m.group(1) + "µ", out)
    return out


def _number_text(value: float) -> str:
    text = f"{value:.6g}"
    return text.replace("e+0", "e").replace("e-0", "e-").replace("e+", "e")


#: Dimensions where a bare ``m`` is milli (a resistor of ``5m``, a delay of ``2m``); for forces,
#: pressures and the like it is metres, which the dimension check then reports.
MILLI_DIMENSIONS = frozenset(
    {"resistance", "capacitance", "inductance", "voltage", "current", "time", "frequency"}
)


def parse_quantity(text: str, default: str | None = None, milli: bool = True) -> Quantity:
    """Read ``text`` as a quantity; *default* is the unit of a bare number or bare prefix.

    A bare ``m`` is milli (``5m`` ohms) unless *milli* is false, when it stays the unit metre.
    """
    m = _NUMBER.match(str(text))
    if not m:
        raise UnitError(f"cannot read {str(text).strip()!r} as a number with an optional unit")
    number = float(m.group(1))
    if not math.isfinite(number):
        raise UnitError(f"{str(text).strip()!r} is not a finite number")
    rest = m.group(2)
    default_dim = _compound(default)[1] if default else None
    if not rest:
        scale, dim = _compound(default) if default else (1.0, _d())
        unit_text = default or ""
    else:
        rest_unit = None
        try:
            rest_unit = _compound(rest)
        except UnitError:
            pass
        # milli-kilograms are written g; and `m` is only a prefix where milli is natural
        bare_prefix = rest in PREFIXES and default != "kg" and (milli or rest != "m")
        if default and bare_prefix and (rest_unit is None or rest_unit[1] != default_dim):
            # "10k" with a default of ohms: a bare prefix, not a unit
            base_scale, dim = _compound(default)
            scale = PREFIXES[rest] * base_scale
            unit_text = rest + default
        elif rest_unit is not None:
            scale, dim = rest_unit
            unit_text = rest
        else:
            raise UnitError(f"unknown unit in {str(text).strip()!r}")
    value = number * scale
    if not math.isfinite(value):
        raise UnitError(f"{str(text).strip()!r} is out of range")
    pretty = f"{_number_text(number)} {pretty_unit(unit_text)}".strip()
    return Quantity(value, dim, pretty)


def quantity(text: str, expect: str = "number", default: str | None = None) -> Quantity:
    """:func:`parse_quantity` that also checks the dimension (*expect* is a key of DIMENSIONS)."""
    if expect not in DIMENSIONS:
        raise ValueError(f"unknown dimension {expect!r}")
    wanted, example, unit = DIMENSIONS[expect]
    q = parse_quantity(
        text, default if default is not None else (unit or None), expect in MILLI_DIMENSIONS
    )
    if q.dim != wanted:
        raise UnitError(f"expected a {expect} (such as {example}), got {str(text).strip()!r}")
    return q


def number(text: str) -> float:
    """A plain finite number (``12``, ``-3.5``, ``1e-3``)."""
    try:
        value = float(str(text).strip())
    except ValueError:
        raise UnitError(f"expected a number, got {str(text).strip()!r}") from None
    if not math.isfinite(value):
        raise UnitError(f"{str(text).strip()!r} is not a finite number")
    return value
