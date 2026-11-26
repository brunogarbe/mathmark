# Example 01: File Include Plugin (`include_plugin`)

This document demonstrates recursive file inclusion using `!include` and `!insert`.

## Main Section

Below we include `data/snippet.md`, which itself includes `data/nested_note.md`:

!include data/snippet.md

## Conclusion

All included content is expanded before block tokenization.
