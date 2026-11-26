---
bibliography: data/references.bib
---

# Example 05: BibTeX Plugin (`bibtex_plugin`)

This example loads external entries from `data/references.bib` (via `front_matter`) and also parses an embedded `::: bibtex` block below:

::: bibtex
@article{shannon1948,
  author  = {Claude E. Shannon},
  title   = {A Mathematical Theory of Communication},
  journal = {Bell System Technical Journal},
  year    = {1948},
  volume  = {27},
  pages   = {379--423},
  doi     = {10.1002/j.1538-7305.1948.tb01338.x}
}
:::
