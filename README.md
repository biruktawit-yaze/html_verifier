# HTML File Validator

A command-line program that reads an HTML file and checks it against the assignment rules. It uses its own stack to check that tags close in the right order.

Third Year Data Structures and Algorithms

## Requirements

Python 3.6 or later. No external libraries.

## Usage

```
python validator.py <file.html>
```

The file must have a `.html` extension and be UTF-8 encoded.

## Output

A valid file prints:

```
Valid HTML under the assignment rules
```

An invalid file prints the first problem and its line number:

```
Line 8: Expected </em>, found </p>
```

| Exit code | Meaning |
|---|---|
| 0 | The file is valid |
| 1 | The file breaks a rule |
| 2 | Wrong usage, or the file could not be read |

## Rules checked

- One `<!DOCTYPE html>` before a single `<html>` root.
- `<html>` contains exactly `<head>` then `<body>`, and these three tags appear nowhere else.
- Text is not allowed outside `<html>`, or directly inside `<html>` or `<head>`.
- Tag names and the doctype are case-insensitive.
- Every ordinary element needs a matching closing tag.
- `br`, `hr`, `img`, `meta`, `link` and `input` are void elements, written with `>` or `/>`.
- Attribute values must be in single or double quotes. A `>` inside quotes is allowed.
- Comments use `<!--` and `-->`.
- A literal `<` in text should be written as `&lt;`.

## How it works

1. `tokenize` splits the source into text, comments, the doctype, opening tags and closing tags, tracking line numbers.
2. `validate` pushes each opening tag and its line number onto the stack. Each closing tag must match the tag on top, which is then popped.
3. Any tag left on the stack at the end is reported as unclosed, with its opening line.

The `Stack` class implements `push`, `pop`, `peek` and `is_empty` using a Python list.

## Limitations

- Scripts, styles and omitted closing tags are not supported.
- Attributes without a value, such as `disabled`, are accepted.
- Duplicate attributes are not checked.
- If a closing tag does not match, the line of that closing tag is reported.
