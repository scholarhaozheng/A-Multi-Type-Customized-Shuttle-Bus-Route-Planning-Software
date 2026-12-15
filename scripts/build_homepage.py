"""Run after editing the homepage CSS/JS; use --check to verify embedded copies."""

import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
import sys


DOCS = Path(__file__).resolve().parents[1] / "docs"
TARGETS = {
    "site-styles": ("style", ("site.css", "method.css")),
    "navigation-script": ("script", ("navigation.js",)),
    "site-script": ("script", ("site.js",)),
    "method-script": ("script", ("method.js",)),
}


class EmbedLocations(HTMLParser):
    """Find unique target elements without matching comments or script strings."""

    def __init__(self, document):
        super().__init__(convert_charrefs=False)
        self.line_offsets = [0] + [match.end() for match in re.finditer("\n", document)]
        self.seen = set()
        self.spans = {}
        self.active = None

    def source_offset(self):
        line, column = self.getpos()
        return self.line_offsets[line - 1] + column

    def handle_starttag(self, tag, attributes):
        identifiers = [value for name, value in attributes if name == "id"]
        matches = [identifier for identifier in identifiers if identifier in TARGETS]
        if not matches:
            return
        identifier = matches[0]
        if len(identifiers) != 1 or identifier in self.seen:
            raise ValueError(f"Expected one unique element with id={identifier!r}.")
        expected_tag = TARGETS[identifier][0]
        if tag != expected_tag:
            raise ValueError(f"id={identifier!r} must belong to a <{expected_tag}> element.")
        if tag == "script" and any(name == "src" for name, _ in attributes):
            raise ValueError(f"Embedded script {identifier!r} must not have a src attribute.")
        self.seen.add(identifier)
        self.active = (identifier, tag, self.source_offset() + len(self.get_starttag_text()))

    def handle_startendtag(self, tag, attributes):
        if any(name == "id" and value in TARGETS for name, value in attributes):
            raise ValueError("Embedding targets must have separate opening and closing tags.")

    def handle_endtag(self, tag):
        if self.active is not None and tag == self.active[1]:
            identifier, _, start = self.active
            self.spans[identifier] = (start, self.source_offset())
            self.active = None


def build(document, docs):
    locations = EmbedLocations(document)
    locations.feed(document)
    locations.close()
    missing = set(TARGETS) - locations.spans.keys()
    if missing:
        raise ValueError("Missing or unclosed embedding target: " + ", ".join(sorted(missing)))

    replacements = []
    for identifier, (tag, filenames) in TARGETS.items():
        pieces = []
        for filename in filenames:
            source = (docs / filename).read_text(encoding="utf-8-sig")
            # HTML raw-text elements close even when the sequence is inside a code string.
            if re.search(r"</" + tag + r"(?=[\t\n\f\r />]|$)", source, re.I | re.ASCII):
                raise ValueError(f"{filename} contains an unsafe </{tag}> closing sequence.")
            pieces.append(source.rstrip("\n"))
        start, end = locations.spans[identifier]
        replacements.append((start, end, "\n" + "\n".join(pieces) + "\n"))
    for start, end, content in sorted(replacements, reverse=True):
        document = document[:start] + content + document[end:]
    return document


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report stale copies without writing")
    args = parser.parse_args()
    try:
        path = DOCS / "index.html"
        original = path.read_bytes()
        document = original.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        generated = build(document, DOCS).encode("utf-8")
        if original == generated:
            print("Homepage embedded styles and scripts are current.")
            return 0
        if args.check:
            print("Homepage is out of date. Run python scripts/build_homepage.py.", file=sys.stderr)
            return 1
        path.write_bytes(generated)
        print("Updated docs/index.html.")
        return 0
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Cannot build homepage: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
