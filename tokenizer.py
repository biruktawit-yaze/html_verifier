import sys

VALID_MESSAGE = "Valid HTML under the assignment rules"
VOID_TAGS = {"br", "hr", "img", "meta", "link", "input"}
SPACE = " \t\n\r\f"
LETTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
NAME_CHARS = LETTERS + "0123456789-"

class HTMLError(Exception):
    def __init__(self, line, message):
        super().__init__(f"Line {line}: {message}")

# simple stack implementation, don't touch
class Stack:
    def __init__(self):
        self.items = []

    def push(self, val):
        self.items.append(val)

    def pop(self):
        if self.is_empty():
            raise IndexError("pop from empty stack")
        return self.items.pop()

    def peek(self):
        return None if self.is_empty() else self.items[-1]

    def is_empty(self):
        return len(self.items) == 0

def skip_space(src, i):
    while i < len(src) and src[i] in SPACE:
        i += 1
    return i

def read_name(src, idx):
    if idx >= len(src) or src[idx] not in LETTERS:
        return "", idx
    start = idx
    while idx < len(src) and src[idx] in NAME_CHARS:
        idx += 1
    return src[start:idx].lower(), idx

def read_closing_tag(src, i, line):
    name, i = read_name(src, i + 2)
    if not name:
        raise HTMLError(line, "Malformed closing tag")
    i = skip_space(src, i)
    if i >= len(src) or src[i] != ">":
        raise HTMLError(line, f"Malformed or unfinished closing tag </{name}>")
    return name, i + 1

# TODO: clean this up later, works for now
def read_opening_tag(src, i, line):
    name, i = read_name(src, i + 1)
    if not name:
        raise HTMLError(line, "Malformed tag (write a literal '<' as &lt;)")
    unfinished = f"Unfinished tag <{name}>"
    malformed = f"Malformed tag <{name}>"

    while True:
        before = i
        i = skip_space(src, i)
        if i >= len(src):
            raise HTMLError(line, unfinished)
        if src[i] == ">":
            return name, False, i + 1
        if src.startswith("/>", i):
            return name, True, i + 2
        if i == before:
            raise HTMLError(line, malformed)

        start = i
        while i < len(src) and src[i] not in SPACE + "\"'<>/=":
            i += 1
        if i == start:
            raise HTMLError(line, malformed)

        after_name = i
        i = skip_space(src, i)
        if i < len(src) and src[i] == "=":
            i = skip_space(src, i + 1)
            if i >= len(src):
                raise HTMLError(line, unfinished)
            quote = src[i]
            if quote not in "\"'":
                raise HTMLError(line, f"Attribute value in <{name}> must be quoted")
            end = src.find(quote, i + 1)
            if end == -1:
                raise HTMLError(line, f"Unfinished quoted value in <{name}>")
            i = end + 1
        else:
            i = after_name


def tokenize(src):
    i = 0
    line = 1
    while i < len(src):
        start = i
        if src[i] != "<":
            i = src.find("<", i)
            if i == -1:
                i = len(src)
            text = src[start:i]
            if text.strip(SPACE):
                leading = text[:len(text) - len(text.lstrip(SPACE))]
                yield "text", text, line + leading.count("\n")
        elif src.startswith("<!--", i):
            end = src.find("-->", i + 4)
            if end == -1:
                raise HTMLError(line, "Unfinished comment")
            i = end + 3
            yield "comment", "", line
        elif src.startswith("<!", i):
            end = src.find(">", i + 2)
            if end == -1:
                raise HTMLError(line, "Unfinished declaration")
            body = src[i + 2:end].lower()
            if not body.startswith("doctype") or body.split() != ["doctype", "html"]:
                raise HTMLError(line, "Invalid declaration, expected <!DOCTYPE html>")
            i = end + 1
            yield "doctype", "", line
        elif src.startswith("</", i):
            name, i = read_closing_tag(src, i, line)
            yield "close", name, line
        else:
            name, self_closing, i = read_opening_tag(src, i, line)
            yield "open", (name, self_closing), line
        line += src.count("\n", start, i)


def validate(src):
    stack = Stack()
    seen_doctype = False
    seen_html = False
    root_children = 0
    line = 1

    for kind, value, line in tokenize(src):
        parent = None if stack.is_empty() else stack.peek()[0]

        if kind == "doctype":
            if seen_doctype or seen_html:
                raise HTMLError(line, "Only one <!DOCTYPE html> is allowed, before <html>")
            seen_doctype = True

        elif kind == "text":
            if parent in (None, "html", "head"):
                where = f"directly inside <{parent}>" if parent else "outside <html>"
                raise HTMLError(line, f"Text is not allowed {where}")

        elif kind == "open":
            name, self_closing = value

            if parent is None:
                if not seen_doctype:
                    raise HTMLError(line, "Missing <!DOCTYPE html> before the root element")
                if seen_html:
                    raise HTMLError(line, f"Only one root element is allowed, found <{name}>")
                if name != "html":
                    raise HTMLError(line, f"Expected <html>, found <{name}>")
                seen_html = True
            elif parent == "html":
                if root_children == 2:
                    raise HTMLError(line, f"Unexpected <{name}> after <body>")
                expected = ("head", "body")[root_children]
                if name != expected:
                    raise HTMLError(line, f"Expected <{expected}>, found <{name}>")
                root_children += 1
            elif name in ("html", "head", "body"):
                raise HTMLError(line, f"<{name}> is not allowed here")

            if name not in VOID_TAGS:
                if self_closing:
                    raise HTMLError(line, f"<{name}> cannot be self-closed")
                stack.push((name, line))

        elif kind == "close":
            if value in VOID_TAGS:
                raise HTMLError(line, f"Void element <{value}> cannot have a closing tag")
            if parent is None:
                raise HTMLError(line, f"Unexpected </{value}> with no open tag")
            if value != parent:
                raise HTMLError(line, f"Expected </{parent}>, found </{value}>")
            if value == "html" and root_children < 2:
                missing = ("head", "body")[root_children]
                raise HTMLError(line, f"<html> is missing <{missing}>")
            stack.pop()

    if not stack.is_empty():
        name, opened = stack.peek()
        raise HTMLError(opened, f"Unclosed tag <{name}>")
    end_line = line
    if not seen_doctype:
        raise HTMLError(end_line, "Missing <!DOCTYPE html>")
    if not seen_html:
        raise HTMLError(end_line, "Missing <html> root element")


def main():
    if len(sys.argv) != 2:
        print("Usage: python validator.py <file.html>")
        return 2
    path = sys.argv[1]
    if not path.lower().endswith(".html"):
        print("Error: the input must be a .html file")
        return 2
    try:
        with open(path, "r", encoding="utf-8-sig") as file:
            source = file.read()
    except UnicodeDecodeError:
        print(f"Error: '{path}' is not valid UTF-8")
        return 2
    except OSError as error:
        print(f"Error: could not read '{path}': {error.strerror}")
        return 2

    try:
        validate(source)
    except HTMLError as error:
        print(error)
        return 1
    print(VALID_MESSAGE)
    return 0

if __name__ == "__main__":
    sys.exit(main())
