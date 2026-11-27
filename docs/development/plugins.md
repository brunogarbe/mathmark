# Writing plugins

A plugin registers parsing rules and renderer hooks on a `MarkdownIt` instance.
The complete pipeline is assembled by
{py:func}`mathmark.create_mathmark_parser`. Keep plugin configuration on the
parser or in the environment, and document emitted tokens and shared state.

Most MathMark fences start as ordinary CommonMark fence tokens. A core rule
recognizes a language name and promotes the token to a domain-specific form.
This preserves ordinary code fences and lets the remaining pipeline attach
attributes, number figures and resolve references.

Use the existing interfaces when extending the language:

- `Token.meta` carries parsed domain objects and diagnostics.
- `state.env` carries front matter, references, settings and required assets.
- `mm_visual` is the shared token for plots, native visual engines, maps, media
  and musical scores; fretboards, chess and engineering diagrams have their own
  token types.
- `visual_assets` and the resource exporter publish generated files and browser
  libraries beside the document.
- Every output format needs a meaningful result or fallback.

Validate configuration and local paths before rendering. Browser JavaScript
should consume normalized data, report loading failures, and retain usable
fallback content. Test integration with attributes, references and included
chapters as well as isolated parsing.

The [plugin index](../plugins/README.md) lists each plugin's token and environment
contract. The [Python plugin API](../api/plugins.md) documents registration
functions and public parsers.
