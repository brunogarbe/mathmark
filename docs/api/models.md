# Domain models

Parsers return these objects after reading and validating source. Renderer
adapters consume the same model to produce the supported output formats.

## Fretboard elements

`Fretboard` contains positions and annotations; its element types describe
individual notes, barres, backgrounds, arrows and layers. See the
[fretboard language reference](../plugins/fretboard.md) for their coordinates.

```{eval-rst}
.. autoclass:: mathmark.plugins.fretboard.model.Dot

.. autoclass:: mathmark.plugins.fretboard.model.Barre

.. autoclass:: mathmark.plugins.fretboard.model.Background

.. autoclass:: mathmark.plugins.fretboard.model.Arrow

.. autoclass:: mathmark.plugins.fretboard.model.Layer
```

## Engineering diagrams

`Header` contains the shared fence options. `Diagram` holds the parsed domain
data and scene, which `EngDiagram` combines with rendered output.

```{eval-rst}
.. autoclass:: mathmark.plugins.engdiag.envelope.Header

.. autoclass:: mathmark.plugins.engdiag.model.Diagram

.. autoclass:: mathmark.plugins.engdiag.scene.Scene

.. autoclass:: mathmark.plugins.engdiag.EngDiagError
```

## Plot elements

`PlotSpec` groups formula curves, data series and surfaces. Formula nodes are
parsed expressions, not executable JavaScript.

```{eval-rst}
.. autoclass:: mathmark.plugins.plot.spec.Curve

.. autoclass:: mathmark.plugins.plot.spec.DataSeries

.. autoclass:: mathmark.plugins.plot.spec.Surface

.. autoclass:: mathmark.plugins.plot.expr.Node
```
