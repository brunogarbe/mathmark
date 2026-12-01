# Example 01: CommonMark

This document demonstrates standard Markdown syntax. For includes, metadata,
attributes, citations and other MathMark features, see
[Example 02: Extensions](../examples/02_extensions.md).

## Headings

Use one to six hash marks for headings. The page title above is a level-one
heading, and this section is a level-two heading.

### A level-three heading

#### A level-four heading

##### A level-five heading

###### A level-six heading

An alternative heading style
----------------------------

This is another level-two heading, written with an underline.

## Paragraphs and line breaks

A blank line starts a new paragraph. Ordinary line breaks within a paragraph
usually render as spaces, so source lines can stay short.

This sentence starts a second paragraph.

Use a backslash at the end of a line for a hard break:\
this text starts on the next line in the same paragraph.

## Emphasis

Use *emphasis* or _another emphasis style_, **strong emphasis** or
__another strong style__, and ***strong emphasis together***.
You can also **combine strong text with *emphasised words***.

## Lists

An unordered list:

- Read the source.
- Render the document.
  - Inspect headings and links.
  - Check the code blocks.
- Try a small edit.

An ordered list:

1. Create a Markdown file.
2. Write a paragraph.
3. Preview the result.

A list item can contain several blocks:

- First paragraph of the item.

  A second paragraph belongs to the same item because it is indented.

  > A blockquote can also belong to a list item.

- The next item.

## Blockquotes

> A blockquote can contain **formatted text** and several paragraphs.
>
> This is a second paragraph in the same quote.
>
> > Blockquotes can be nested.

## Code

Inline code uses backticks: `print("Hello, Markdown!")`.
To include a literal backtick, use a longer delimiter: ``code with a ` inside``.

A fenced code block can name its language:

~~~python
def greet(name: str) -> str:
    return f"Hello, {name}!"

print(greet("reader"))
~~~

Code can also be indented by four spaces:

    total = 2 + 3
    print(total)

Longer fences can contain shorter fences literally:

````markdown
```text
This is a fenced code block.
```
````

## Links and autolinks

An inline link can have a title:
[CommonMark](https://commonmark.org/ "CommonMark home page").

Reference-style links keep the destination separate:
[CommonMark documentation][commonmark] and the shorter [project home].

Angle brackets create an autolink: <https://commonmark.org/>.

[commonmark]: https://commonmark.org/help/ "CommonMark quick reference"
[project home]: https://commonmark.org/

## Images

Images use an exclamation mark before the link syntax. This example uses a local
image already included in the repository:

![Teaching robot used in the scene-graph example](data/teaching-robot.png "Teaching robot")

## Escapes and character references

Escape punctuation to show it literally: \*asterisks\*, \_underscores\_,
\[square brackets\] and \# a hash mark.

Character references also work: &amp;, &lt;, &gt;, &copy; and &#945;.

## Thematic breaks

A line containing three or more hyphens, asterisks or underscores creates a
thematic break. Keep a blank line before it:

---

This paragraph follows the thematic break.

***

This paragraph follows another thematic break.

## Continue with extensions

Tables, task lists, front matter and MathMark-specific blocks extend the
CommonMark syntax shown here. Continue with [Example 02](../examples/02_extensions.md) for
the core MathMark extensions.
