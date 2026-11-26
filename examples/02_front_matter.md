---
title: "Modular Markdown Parsing with *Front Matter* and $E = m c^2$"
subtitle: "Example 02: YAML Front-Matter Extraction"
authors:
  - name: "Ada Lovelace"
    affiliation: "Analytical Engine Institute"
  - name: "Alan Turing"
    affiliation: "Bletchley Park"
date: "2026-11-14"
abstract: "This front matter is parsed into `env['front_matter']` while inline Markdown and math inside metadata strings are rendered into `env['front_matter_rendered']`."
---

# Document Body

The YAML front matter above was stripped from the rendered body and stored in `env["front_matter"]`.
