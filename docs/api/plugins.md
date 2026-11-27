# Plugin and domain APIs

Plugin functions take a `MarkdownIt` instance and register their rules. See the
[plugin development guide](../development/plugins.md) for the token/environment
contract and the [language reference](../plugins/README.md) for authoring syntax.

```{eval-rst}
.. automodule:: mathmark.plugins
   :members: include_plugin, yaml_front_matter_plugin, advanced_attrs_plugin, math_plugin, bibtex_plugin, citation_plugin, academic_containers_plugin, poetry_plugin, section_wrapper_plugin, xref_plugin, fretboard_plugin, chess_plugin, engdiag_plugin, code_plugin, visual_plugin
   :imported-members:
```

## Fretboards

```{eval-rst}
.. autofunction:: mathmark.parse_fretboard
```

```{eval-rst}
.. autoclass:: mathmark.Fretboard
```

## Engineering diagrams

```{eval-rst}
.. autofunction:: mathmark.parse_engdiag
```

```{eval-rst}
.. autoclass:: mathmark.plugins.engdiag.EngDiagram
```

```{eval-rst}
.. autofunction:: mathmark.plugins.engdiag.draw
```

## Plots

```{eval-rst}
.. autofunction:: mathmark.plugins.plot.parse_plot
```

```{eval-rst}
.. autoclass:: mathmark.plugins.plot.PlotSpec
```
