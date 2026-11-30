---
name: mathmark-summaries
description: "Write source-faithful summaries and study notes in MathMark Markdown, selecting appropriate extensions such as guitar fretboards, equations, chess diagrams and poetry. Use when MathMark output is requested or required by project instructions."
---

# MathMark summaries

Produce a `.md` source document that uses MathMark extensions to explain the
supplied material. Read [the authoring reference](references/authoring.md)
before drafting; it contains the output contract and supported syntax.

Preserve the requested language, audience, length and destination. Here,
"summary" includes study notes and lesson recaps; it does not imply a career CV.
If the source is missing, request it rather than inventing its contents.

Select extensions by subject and explanatory purpose:

- Guitar technique, chord voicings, scales or fretboard harmony: include a
  `fretboard` fence when positions are available. Use a named chord plus `shape`
  for fingerings, `notes` matrices for patterns, and layers for harmonic overlays.
- Mathematics or quantitative science: use inline/display math for relevant
  relationships. Use supported statement containers only when appropriate.
- Chess positions or played sequences: use `chess` or `pgn` fences with supported
  source data.
- Circuits and engineering systems: use the appropriate `eng-*` fence when the source
  supplies the model. `eng-circuit` accepts inline SPICE or a supplied netlist file;
  preserve node names and distinguish source facts from illustrative examples.
- Poetry or literary analysis: use `::: poem` for source-supplied verse, preserving
  wording, stanza breaks and indentation. Credit the author and cite a known edition;
  do not manufacture a quotation or bibliography entry.
- Other subjects: use a supported `definition`, `example` or `remark` container
  for an appropriate concept, example or key takeaway, with cross-references
  when useful. Do not force an unrelated diagram or invent an extension.

Include at least one meaningful MathMark extension in each summary. Ordinary
Markdown remains appropriate for the surrounding prose, headings and lists.

Use source-supported positions, formulas and claims. If an added example helps,
label it as an illustrative addition and verify it independently. A guitar
biography alone does not establish a chord, tuning or scale position. For
nonstandard tunings, preserve explicit labels instead of relying on standard
guitar interval inference. If a required diagram lacks necessary data, request
the data or clearly state the limitation; do not fabricate source evidence.

Deliver the raw Markdown body, including its actual extension fences. Do not
wrap the whole answer in an outer code fence unless the user requests a code
listing. Save the source directly when files are requested. A rendered preview
is supplementary. Do not run a Markdown-to-Markdown export as the source-saving
step: MathMark replaces valid fretboards with SVG links in that export.

When execution is available, use the same MathMark checkout/version as the
consumer. Validate with the bundled script, resolving the script path relative
to this skill folder:

```text
python <skill-directory>/scripts/validate_summary.py summary.md
python <skill-directory>/scripts/validate_summary.py summary.md --require fretboard
python <skill-directory>/scripts/validate_summary.py poem-notes.md --require poetry
python <skill-directory>/scripts/validate_summary.py circuit-notes.md --require engdiag
```

Fix syntax errors before delivery. Also check factual fidelity and whether the
chosen extension actually explains the material; the script cannot judge those.
Preserve requested presentation settings: front matter selects a named page theme,
while custom TOML paths are caller options. The authoring reference covers theme
precedence, chess defaults and the assets needed beside a rendered preview.
If MathMark is unavailable, report that parsing was not verified. Do not claim
the skill installs MathMark or adds rendering support to another AI application's
Markdown viewer.
