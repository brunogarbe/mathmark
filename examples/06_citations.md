# Example 06: Inline Citations (`citation_plugin`)

Pandoc-style inline citations support prefixes, locators, and multiple keys:

- Foundational literate programming work [see @knuth1984, pp. 99-101].
- Document preparation systems and relativity [@lamport1994; @einstein1905, sec. 2].
- Missing citation fallback when an entry is absent [@unknown2026].

::: bibtex
@article{knuth1984,
  author  = {Donald E. Knuth},
  title   = {Literate Programming},
  journal = {The Computer Journal},
  year    = {1984}
}

@book{lamport1994,
  author    = {Leslie Lamport},
  title     = {LaTeX: A Document Preparation System},
  publisher = {Addison-Wesley},
  year      = {1994}
}

@article{einstein1905,
  author  = {Albert Einstein},
  title   = {Zur Elektrodynamik bewegter K{\"o}rper},
  journal = {Annalen der Physik},
  year    = {1905}
}
:::
