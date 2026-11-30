# Generate summaries with MathMark in other AI projects

Use a reusable authoring skill to teach the notation, project instructions to
make MathMark the default output, and a parser check to enforce required syntax.
The AI writes MathMark Markdown directly; MathMark renders it afterward.
No special model training or MCP server is necessary for this file-based workflow.

Here, "summary" means a recap, synthesis or study note, rather than a career CV.

## The portable package

The repository includes two portable skills:

- [mathmark-authoring](../skills/mathmark-authoring/SKILL.md) covers the full
  authoring workflow, with separate references for math, diagrams, poetry and
  document structure. `just skill-guide` assembles it into one guide for tools
  that need a single file.
- [mathmark-summaries](../skills/mathmark-summaries/SKILL.md) focuses on faithful
  summaries and study notes, with a self-contained reference and feature validator.

The summary package contains:

```text
skills/mathmark-summaries/
    SKILL.md
    agents/openai.yaml
    references/authoring.md
    scripts/validate_summary.py
```

Copy the **entire folder**. The skill and its reference do not depend on this
repository's documentation paths. The validator needs a Python environment
with the intended MathMark checkout installed. For example:

```powershell
python -m pip install -e 'D:\Projects\Code\mathmark'
```

Use the same checkout/version in the generating and rendering projects. The
included syntax reference describes this repository's extensions; a different
package with a similar name may not provide them. The skill does not install
MathMark or add extension rendering to an AI application's built-in viewer.

## Codex projects

Copy `mathmark-summaries` into `.agents/skills/` inside the destination project.
For personal use across repositories, current Codex documentation lists
`~/.agents/skills/` as the user location. Skills can be invoked explicitly or
selected implicitly from their description. See the official
[skills documentation](https://learn.chatgpt.com/docs/build-skills).

From this repository, a project-local copy in PowerShell looks like:

```powershell
$destinationProject = 'D:\Projects\MySummaryProject'
$destinationSkills = Join-Path $destinationProject '.agents\skills'
New-Item -ItemType Directory -Force -Path $destinationSkills | Out-Null
Copy-Item -LiteralPath '.\skills\mathmark-summaries' -Destination $destinationSkills -Recurse
```

Choose a destination without an existing copy, or merge updates deliberately.
The source folder under `skills/` is a distributable package; that path alone
does not register it in another project.

Invoke it in a prompt:

```text
Use $mathmark-summaries to summarize the attached guitar lesson in Portuguese.
Save resumo.md as MathMark source. Include a fretboard diagram for each
position taught in the lesson and validate with --require fretboard.
Preserve the source's tuning, key and musical claims.
```

To make this the standing convention, add the following to the destination
project's existing `AGENTS.md` without replacing its other instructions:

```markdown
## Summary output

Write summaries and study notes as MathMark Markdown source (.md).
Use the mathmark-summaries skill and read its authoring reference.
Include a meaningful extension; use a remark/definition/example for prose topics.
Choose extensions that explain the subject: fretboard fences for taught guitar
positions, math notation for equations, chess/PGN for supplied chess data, and
plot, map or video fences when the source supplies the data, coordinates or address.
Use eng-* fences for supplied engineering models; preserve SPICE node names and values.
For quoted poetry, use ::: poem with source line/stanza breaks and author attribution.
Preserve source-supported facts and distinguish added illustrative examples.
Save the original source with extension fences; previews are supplementary.
Validate before delivery. For guitar-position summaries, require fretboard.
```

Codex reads project guidance from `AGENTS.md`; see the official
[project instructions guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md).
The policy supplies the standing requirement, while the skill supplies syntax
and workflow. Automatic skill selection alone is not a hard output guarantee.

## Other assistants and API applications

For an assistant supporting compatible skill folders, use its documented skill
installation mechanism. Otherwise, supply the body of `SKILL.md` and
`references/authoring.md` as project knowledge or application instructions, and
explicitly instruct the model to follow them when producing summaries.
Uploading a reference alone does not guarantee it will be consulted.

A short instruction for a project or application is:

```text
All summary deliverables must be MathMark Markdown source.
Follow the supplied MathMark authoring reference. Select supported extensions
by subject. For guitar instruction with known positions, write actual
fretboard fences rather than screenshots, generic code or SVG links.
Do not invent musical data missing from the source. Preserve the original
.md source; generate an HTML preview separately when tools are available.
```

An application can enforce this with a generation loop:

1. Determine required features from the source and the user's request.
2. Ask the model for the Markdown document, supplying the authoring reference.
3. Parse the returned source and check required features with the validator.
4. If validation fails, return its errors to the model for correction; cap
   retries and report unresolved failures.
5. Store the original `.md` only after acceptance, then render an optional preview.

The host application should set requirements such as `fretboard` itself, rather
than accepting the model's assertion that it used the feature. Parser checks
establish syntax and feature presence. Source fidelity, musical correctness
and whether a diagram helps the summary require a separate content review.

## Example guitar output

For a lesson that teaches the open A minor chord, the generated source could be:

````markdown
# Open A minor chord

The A minor triad contains A, C and E. In standard tuning, this voicing leaves
the A and high E strings open and mutes the low E string.

```fretboard {#fig-am}
chord: Am
root: A
shape: x02210
orientation: vertical
```

Practice the fingering in [[#fig-am]], checking each sounding string separately.
````

The diagram is part of the Markdown source. A lesson about scale positions
would instead use an ASCII `notes` matrix or explicit `string@fret` positions.
A guitar biography with no musical positions does not justify inventing a
diagram; an added example must be explicitly identified and appropriate.

## Example poetry output

Use a poem environment when discussing supplied verse. The following is original
illustrative verse credited to the project, not a quotation from another author:

```markdown
---
title: Notes on an original poem
---

::: poem #poem-evening title="Evening" author="MathMark contributors"
A lamp keeps watch.
  The window holds the rain.

We turn the page
  and leave a little light.
:::

The blank line in [[#poem-evening]] marks a stanza boundary.
```

For a quoted poem, preserve the supplied wording and layout. A header can add
`cite="[@known-key, ll. 1–4]"` when the document contains a verified bibliography
entry for that source edition. Do not create a quotation, author or publication
to fill in missing evidence. A direct author credit does not require a bibliography.
See the [poetry reference](plugins/poetry.md) for complete attribution rules.

Use the summary validator with `--require poetry` when the requested summary must
contain actual verse. It requires a nonempty poem environment, rather than an
empty container or a code listing of the notation.

## Validate and preview

Run these commands using the environment where MathMark is installed. These
paths assume the skill has been copied into the destination project's
`.agents/skills/` directory:

```text
python .agents/skills/mathmark-summaries/scripts/validate_summary.py resumo.md --require fretboard
python .agents/skills/mathmark-summaries/scripts/validate_summary.py poem-notes.md --require poetry
python .agents/skills/mathmark-summaries/scripts/validate_summary.py circuit-notes.md --require engdiag
mathmark resumo.md -f html -o resumo.html
```

`--require math`, `--require chess`, `--require poetry` and `--require engdiag` are also supported; requirements may be
repeated. Even without a specific requirement, the validator requires a diagram,
equation, nonempty poem or supported statement container, so plain Markdown alone does not
satisfy this summary workflow. The check exits with 0 on acceptance, 1 on validation
or source-read errors, and 2 when MathMark is unavailable or arguments are invalid.

The validator reports parser warnings, invalid fretboard/chess/engineering blocks, engineering solver notes, invalid
front matter, malformed or unclosed poems, failed includes, missing citations and
unresolved cross-references.
It does not validate rendered page layout or compile TeX/PDF.

Save the AI's original text directly as `.md`. **Do not use `-f markdown` as a
source-saving step**: valid fretboards become SVG image links in that export.
HTML previews embed the diagrams by default. For separate SVG asset export,
see [the fretboard API guide](plugins/fretboard.md#saving-svg-assets).

For circuit notes, use `eng-circuit` with `netlist: spice` for an inline model, or `spice:` for a
supplied file under the document folder. Node punctuation is meaningful: `mid_1` and `mid-1` are
different nodes. See the [engineering reference](plugins/engdiag.md#spice-netlists).

Preserve a requested page theme with a front-matter name such as `theme: tufte`. Caller `--theme`
options take precedence, and a custom TOML path is accepted only from the caller. The page theme
also supplies chess defaults; `theme: green` inside a chess block selects only board colours.
Keep `css/`, `js/` and media assets with linked previews; see [themes](themes.md#change-a-style).
