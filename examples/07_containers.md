# Example 07: Academic Containers (`academic_containers_plugin`)

## 1. Theorem, Lemma, and Proof (`theorem_plugin`)

::: theorem #thm-cauchy .important title="Cauchy-Schwarz Inequality"
For all vectors $u$ and $v$ of an inner product space, $|\langle u, v \rangle|^2 \le \langle u, u \rangle \cdot \langle v, v \rangle$.
:::

::: lemma #lem-pos title="Positivity"
An inner product is positive-definite on any non-zero vector.
:::

::: proof
The inequality follows immediately by expanding $\langle u - \lambda v, u - \lambda v \rangle \ge 0$.
:::

## 2. Figure Container (`figure_plugin`)

::: figure #fig-arch caption="Figure 1: Modular Markdown-it-py Plugin Pipeline"
```text
[Source Markdown] --> [Core/Block/Inline Rules] --> [Token Stream] --> [Renderers]
```
:::

## 3. CSV Table Embedding (`csv_table_plugin`)

![Plugin Benchmark Results](data/benchmarks.csv){as=table #tbl-benchmarks}
