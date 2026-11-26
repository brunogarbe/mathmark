---
title: "Rust by Building a Tiny Sensor Reader"
subtitle: "Ownership, borrowing and errors in one small program"
lang: en
highlighter: prism
highlight_theme: tomorrow
abstract: >
  Parse a line of sensor readings, borrow the resulting collection and report
  a mean without hidden panics. A deliberately rejected program makes ownership
  visible; the complete version uses only Rust's standard library.
---

# The problem: a line arrives from a sensor

Suppose a device sends `"18.5, 19.0, 20.0"`. Our program should parse it into
numbers and calculate their mean. Empty input and malformed text are different
conditions: an empty collection has no mean; an invalid number is a parse error.

The Rust Book explains ownership as rules governing who is responsible for a
value and when it is dropped [@ownership]. References let functions use values
without taking ownership [@borrowing]. See the official
[ownership chapter](https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html)
and [borrowing chapter](https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html).
The sensor application here is an original worked example.

# First encounter: a move

This small program is **intentionally invalid**. Save it separately from the
working application if you want to inspect the compiler diagnostic.

```rust {.numberLines title="move_error.rs" hl=4}
fn main() {
    let readings = String::from("18.5, 19.0, 20.0");
    let transferred = readings;
    println!("{readings}"); // Error: ownership was moved.
    println!("{transferred}");
}
```

`String` owns its allocation. The assignment transfers that ownership; it does
not create a second independent owner. The compiler rejects the later use of the
old binding. Calling `clone()` would create an owned copy, but our next function
only needs to read the text, so borrowing is a better fit.

```mermaid {#fig-borrow caption="Ownership and temporary access in the sensor program"}
flowchart LR
  A[main owns String] -->|borrow as str| B[parse_readings]
  B -->|return owned Vec| C[main owns readings]
  C -->|borrow as slice| D[mean]
  D -->|return Option| E[main prints result]
```

Arrows in [[#fig-borrow]] describe access and return values, not moving every
object down a pipeline.

# A complete program

```rust {.numberLines title="sensor.rs" hl=13-18}
use std::num::ParseFloatError;

fn parse_readings(text: &str) -> Result<Vec<f64>, ParseFloatError> {
    if text.trim().is_empty() {
        return Ok(Vec::new());
    }
    text.split(',')
        .map(str::trim)
        .map(str::parse::<f64>)
        .collect()
}

fn mean(values: &[f64]) -> Option<f64> {
    if values.is_empty() {
        None
    } else {
        Some(values.iter().sum::<f64>() / values.len() as f64)
    }
}

fn main() -> Result<(), ParseFloatError> {
    let text = String::from("18.5, 19.0, 20.0");
    let readings = parse_readings(&text)?;
    match mean(&readings) {
        Some(value) => println!("mean = {value:.2}"),
        None => println!("no readings"),
    }
    println!("original input: {text}");
    Ok(())
}
```

Compile and run with a Rust toolchain:

```bash
rustc --edition=2021 sensor.rs -o sensor
./sensor
```

On Windows, run `.\sensor.exe` after compilation. The printed mean is `19.17`
after rounding; the original text is still available because parsing borrowed it.

Three details are worth tracing. `&str` accepts borrowed text without requiring
the caller to transfer its `String`. `collect()` gathers successful parses into
a vector or returns a parse error. The `?` propagates that error from `main`;
it does not convert a bad reading into zero.

# Distinguish two kinds of absence

| Input | Parsing | Mean |
| --- | --- | --- |
| `18.5, 19.0, 20.0` | Three values | Approximately 19.1667 |
| Empty text | Empty vector | `None` |
| `18.5, broken` | `Err` | Not calculated |

This example deliberately accepts any value recognized by Rust's `f64` parser,
including non-finite values. A production sensor reader should apply a separate
domain check such as `is_finite()` and an allowed measurement range.

**Exercise:** change `mean` to return both minimum and maximum without consuming
the vector. Then design an error enum distinguishing invalid text from a
physically impossible measurement. Test the empty case before the normal case.

::: bibtex
@misc{ownership,
  author = {The Rust Project},
  title = {The Rust Programming Language: What Is Ownership?},
  year = {n.d.},
  url = {https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html}
}
@misc{borrowing,
  author = {The Rust Project},
  title = {The Rust Programming Language: References and Borrowing},
  year = {n.d.},
  url = {https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html}
}
:::
