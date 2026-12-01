# `include_plugin`

Recursive file inclusion, expanded **before** block tokenization. Module: `mathmark.plugins.include`.
Example: [File includes in `examples/02_extensions.md`](../../examples/02_extensions.md#sec-include).

## Syntax

```markdown
!include data/snippet.md
!insert  data/other.md
![Caption](data/part.md)
```

- `!include` and `!insert` are synonyms and must be alone on a line.
- Image-style includes (`![label](target)`) are treated as includes when the target ends in `.md`,
  `.markdown`, `.smark` or `.sm`.
- Paths are relative to the including file's directory, falling back to `base_dir` and the front-matter
  `resource-path` directories.
- `resource-path` is read before expansion; its directories remain relative to the document root
  when included chapters include other files. Explicit `env["resource_paths"]` takes precedence.
- Directives inside fenced or indented code blocks are left untouched.
- Included files may include other files; circular includes are detected.

## Options

`include_plugin(md, *, base_dir=None, strict=False, emit_comments=False, allow_outside_base=False)`

| Option | Default | Meaning |
| --- | --- | --- |
| `base_dir` | cwd | Root for relative includes (`env["base_dir"]` wins). The CLI sets it to the input file's folder. |
| `strict` | `False` | Raise `FileNotFoundError` / `RecursionError` instead of emitting an error comment. |
| `emit_comments` | `False` | Wrap included text in `<!-- begin include: path -->` / `<!-- end include: path -->`. |
| `allow_outside_base` | `False` | Allow absolute paths and `..` escapes. Leave off for untrusted input. |

## Output and `env`

- Missing files, circular references and blocked paths become `<!-- Error: ... -->` comments, rendered as
  real HTML comments (an `include_comment` token).
- `env["included_source"]` holds the fully expanded Markdown.
- Reads `env["base_dir"]`, `env["resource_paths"]`, `env["source_file"]`.
- Formats: expansion happens on the source, so every output format sees the merged document.
