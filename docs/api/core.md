# Parsing and rendering

```python
from mathmark import render_mathmark

html = render_mathmark("---\ntitle: Example\n---\n\nThe value is $x^2$.")
```

`render_mathmark` returns a string. The command-line interface additionally
exports the files recorded in the environment, including stylesheets, browser
libraries and generated image/media assets. For file publication, the CLI is
the most direct entry point.

```{eval-rst}
.. autofunction:: mathmark.create_mathmark_parser
```

```{eval-rst}
.. autofunction:: mathmark.render_mathmark
```
