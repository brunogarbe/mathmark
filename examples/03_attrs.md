# Custom Attributes Heading {#sec-attrs .hero data-role="title"}

This paragraph has custom classes and data attributes attached at the end. {#p-intro .lead data-track="true"}

Inline elements also support attributes:
- A styled [external link](https://executablebooks.org){#lnk-eb .external target="_blank"}
- Highlighted `inline_code()`{#code-1 .snippet}
- Emphasized *important term*{.term #em-1} and **bold alert**{.alert #str-1}

> Blockquotes, lists, and tables can be annotated using an attributes-only paragraph right below them.
{#quote-1 .callout}

| Feature | Status |
| :--- | :--- |
| Headings | Supported |
| Tables | Supported |

{#tbl-features .striped}

```python {#code-demo .highlight data-lang="py"}
def greet(name: str) -> str:
    return f"Hello, {name}!"
```
