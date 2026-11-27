# Python API

The main entry points create a configured parser or render a complete document.
Individual plugins can also be composed with `markdown-it-py`. These pages
document the public interfaces; implementation modules remain available in the
source tree.

```{eval-rst}
.. autosummary::

   mathmark.create_mathmark_parser
   mathmark.render_mathmark
   mathmark.check.check_source
```

```{toctree}
:maxdepth: 1

core
validation
plugins
models
renderers
```
