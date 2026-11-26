---
title: "Code in multiple languages"
subtitle: "Example 14: Standard Markdown code fences"
abstract: "Programming, web, configuration and shell examples with explicit language names."
---

# Code fences

Put a language name after the opening three backticks to identify a code block.
The language is preserved as a `language-*` class in HTML and as the fence language
in Markdown and Typst output. The snippets below are displayed as source code;
rendering this document does not execute them.

In HTML, [Prism.js](../docs/plugins/code.md) colours the code and each block has
**Copy** and **Download** buttons. Prism ships with MathMark, so the page works offline.
Add options in braces after the language: `.numberLines` for line numbers, `startFrom=10`
for the first number, `hl=2,4-6` to highlight lines and `title="solver.py"` for a title
and the download file name. `highlighter: none` in the front matter (or
`--highlighter none`) turns the colours off.

```python {.numberLines startFrom=10 hl=3 title="squares.py"}
numbers = [1, 2, 3, 4]
squares = [n * n for n in numbers]
print(sum(squares))  # this line is highlighted
```

# The same calculation in different languages

Each example computes the sum of the squares of `1`, `2`, `3` and `4`, producing `30`.

## Python

```python
def sum_of_squares(values: list[int]) -> int:
    """Return the sum of the squared values."""
    return sum(value * value for value in values)


print(sum_of_squares([1, 2, 3, 4]))  # 30
```

## JavaScript

```javascript
function sumOfSquares(values) {
  return values.reduce((total, value) => total + value * value, 0);
}

console.log(sumOfSquares([1, 2, 3, 4])); // 30
```

## TypeScript

```typescript
function sumOfSquares(values: readonly number[]): number {
  return values.reduce((total, value) => total + value * value, 0);
}

const values: readonly number[] = [1, 2, 3, 4];
console.log(sumOfSquares(values)); // 30
```

## C

```c
#include <stddef.h>
#include <stdio.h>

int sum_of_squares(const int values[], size_t count) {
    int total = 0;
    for (size_t i = 0; i < count; ++i) {
        total += values[i] * values[i];
    }
    return total;
}

int main(void) {
    const int values[] = {1, 2, 3, 4};
    printf("%d\n", sum_of_squares(values, sizeof values / sizeof values[0]));
    return 0;
}
```

## C++

```cpp
#include <iostream>
#include <numeric>
#include <vector>

int main() {
    const std::vector<int> values{1, 2, 3, 4};
    const int total = std::inner_product(
        values.begin(), values.end(), values.begin(), 0);
    std::cout << total << '\n'; // 30
}
```

## Java

```java
import java.util.Arrays;

public class SumOfSquares {
    public static void main(String[] args) {
        int[] values = {1, 2, 3, 4};
        int total = Arrays.stream(values).map(value -> value * value).sum();
        System.out.println(total); // 30
    }
}
```

## Rust

```rust
fn sum_of_squares(values: &[i32]) -> i32 {
    values.iter().map(|&value| value * value).sum()
}

fn main() {
    println!("{}", sum_of_squares(&[1, 2, 3, 4])); // 30
}
```

## Go

```go
package main

import "fmt"

func sumOfSquares(values []int) int {
    total := 0
    for _, value := range values {
        total += value * value
    }
    return total
}

func main() {
    fmt.Println(sumOfSquares([]int{1, 2, 3, 4})) // 30
}
```

## SQL

This query can be run in SQLite. The result column `sum_of_squares` contains `30`.

```sql
WITH samples(value) AS (
    VALUES (1), (2), (3), (4)
)
SELECT SUM(value * value) AS sum_of_squares
FROM samples;
```

# Web source

HTML tags and special characters inside fences are shown literally. The page below
is a source example; it does not create a second page or load its stylesheet.

## HTML

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <title>Calculation results</title>
    <link rel="stylesheet" href="results.css">
  </head>
  <body>
    <main class="results">
      <h1>Results &amp; observations</h1>
      <p>The sum of squares is <strong>30</strong>.</p>
    </main>
  </body>
</html>
```

## CSS

```css
.results {
  max-width: 42rem;
  margin: 2rem auto;
  padding: 1.5rem;
  border-left: 4px solid #0d9488;
  font-family: system-ui, sans-serif;
}

.results strong {
  color: #0f766e;
}
```

# Structured data

These JSON and YAML blocks describe the same calculation. They are example data,
independent of the document's front matter.

## JSON

```json
{
  "calculation": "sum_of_squares",
  "values": [1, 2, 3, 4],
  "expected": 30,
  "verified": true
}
```

## YAML

```yaml
calculation: sum_of_squares
values: [1, 2, 3, 4]
expected: 30
verified: true
```

# Rendering this document

Run these commands from the MathMark project directory after installing its
dependencies. Both shells render this document into `output/14_code.html`.

## Bash

```bash
uv run mathmark check --strict examples/14_code.md
uv run mathmark examples/14_code.md --embed-css -o output/14_code.html
```

## PowerShell

```powershell
uv run mathmark check --strict examples/14_code.md
uv run mathmark examples/14_code.md --embed-css -o output/14_code.html
```

To render all numbered examples, run `uv run python examples/run_all.py`.
