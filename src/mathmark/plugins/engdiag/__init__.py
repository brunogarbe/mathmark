"""EngDiag: fenced ``eng-<dialect>`` blocks for engineering diagrams.

One envelope (the fence name, an optional YAML header, quantities with units, ``$...$`` labels) and
a dialect per domain, all drawn natively from one scene that becomes SVG (HTML, Typst, Markdown) or
TikZ (LaTeX). See ``docs/plugins/engdiag.md`` for the language.

====================  ========================================================================
``eng-circuit``       analog/power schematics from an lcapy-style netlist, with ``H(s)``
``eng-logic``         gate diagrams from Boolean expressions, with truth tables
``eng-timing``        WaveDrom's WaveJSON: waveforms and register bit fields
``eng-block``         control, DSP and communication block diagrams, with step and Bode plots
``eng-mech``          lumped mass-spring-damper and rotational systems, with equations
``eng-fbd``           free-body and kinetic diagrams (statics, dynamics, ropes over pulleys)
``eng-optics``        paraxial ray diagrams, real lens layouts and laser benches
``eng-beam``          beams, frames and trusses: reactions, shear, moment, deflection
``eng-plot``          Bode, step, root locus, Nyquist, constellation, eye and BER plots
====================  ========================================================================
"""

from __future__ import annotations

from .envelope import IMPLEMENTED, RESERVED, EngDiagError, Header
from .index import (
    DIALECTS,
    EngDiagram,
    draw,
    engdiag_plugin,
    has_diagrams,
    parse_engdiag,
    render_other,
)
from .model import Diagram
from .scene import Scene, to_svg, to_tikz
from .units import Quantity, UnitError, parse_quantity, quantity

__all__ = [
    "DIALECTS",
    "IMPLEMENTED",
    "RESERVED",
    "Diagram",
    "EngDiagError",
    "EngDiagram",
    "Header",
    "Quantity",
    "Scene",
    "UnitError",
    "draw",
    "engdiag_plugin",
    "has_diagrams",
    "parse_engdiag",
    "parse_quantity",
    "quantity",
    "render_other",
    "to_svg",
    "to_tikz",
]
