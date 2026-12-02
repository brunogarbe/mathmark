---
title: "A table of contents beside the page"
subtitle: "A sidebar that folds, follows the reader and can be put away"
lang: en
toc: left
---

# Where it goes

The sidebar on the left lists the headings of this page. Which side it sits on comes from the
theme (`position` under `[toc]`); a document can pick its own with the front-matter key
`toc: left`, `toc: right` or `toc: none`, and the command line with `--toc left`. This page
asks for the left.

On a narrow window the sidebar is a drawer that slides in from the same side when you press the
**Contents** button. When the page is printed the sidebar is left out.

# Folding by level

Headings nest by level. Only the section you are reading shows its sub-sections; the others are
folded. A small chevron at the right of an entry (it shows when the pointer is over the list, or
when you Tab to it) folds or unfolds that branch by hand: press Enter or Space.

## Unfolding on the way

While you scroll, the sidebar unfolds the branch you are reading, highlights the entry and its
parents, and folds the branch again when you move to another section. A branch you opened or
closed yourself stays as you left it until you reach another top-level section.

### Three levels down

A third level is listed too. The theme's `depth` option says how many levels of nesting the
sidebar shows (up to 6).

#### Four levels down

The default depth is 4, so this heading is the last one listed.

##### Five levels down

This heading is left out of the sidebar with the default depth.

## The heading in view

The entry for the section you are reading is highlighted and marked with `aria-current`, so
assistive technology announces it too.

# Math in headings: $e^{i\pi}+1=0$

Headings keep their inline code, emphasis and equations, which MathJax typesets in the sidebar
just as in the page.

## Leaving a heading out {.no-toc}

A heading with the class `no-toc` is not listed.

# Filler to scroll through

The next sections are only here to give the page some length, so the sidebar has something to
follow as you scroll.

## First stretch

Calculus is a mathematical discipline focused on limits, continuity, derivatives, integrals and
infinite series. Many of its elements appeared in ancient Greece, then in China and the Middle
East, and later again in medieval Europe and in India. Infinitesimal calculus was developed in
the late seventeenth century by Isaac Newton and Gottfried Wilhelm Leibniz independently of
each other.

Archimedes developed the method of exhaustion, which foreshadows the limit, to calculate areas
and volumes; he also invented heuristics that resemble the methods of integral calculus.
The Chinese mathematician Liu Hui used the same method in the third century to find the area of a
circle, and his successors extended it to volumes.

Calculus is a mathematical discipline focused on limits, continuity, derivatives, integrals and
infinite series. Many of its elements appeared in ancient Greece, then in China and the Middle
East, and later again in medieval Europe and in India.

## Second stretch

Madhava of Sangamagrama and the Kerala school of astronomy and mathematics stated components of
calculus such as the Taylor series and infinite series approximations, in the fourteenth century.

Calculus is a mathematical discipline focused on limits, continuity, derivatives, integrals and
infinite series. Many of its elements appeared in ancient Greece, then in China and the Middle
East, and later again in medieval Europe and in India.

Archimedes developed the method of exhaustion, which foreshadows the limit, to calculate areas
and volumes; he also invented heuristics that resemble the methods of integral calculus.

### A subsection

Newton and Leibniz gave calculus its notation and its rules, and the dispute over who came first
lasted for decades.

Calculus is a mathematical discipline focused on limits, continuity, derivatives, integrals and
infinite series. Many of its elements appeared in ancient Greece, then in China and the Middle
East, and later again in medieval Europe and in India.

### Another subsection

Cauchy, Riemann and Weierstrass later made the foundations rigorous with limits.

Calculus is a mathematical discipline focused on limits, continuity, derivatives, integrals and
infinite series. Many of its elements appeared in ancient Greece, then in China and the Middle
East, and later again in medieval Europe and in India.

# Last section

The last entry is highlighted when you reach the end of the page, even though this section is
short.
