"""A small document tree for XHTML, built with the standard library parser.

The tree keeps every text node of the source. The converter and the text check
read the same tree, but they walk it with separate code.
"""
from __future__ import annotations

from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "param", "source", "track", "wbr"}
# Elements whose text is not part of the reading text.
HIDDEN = {"script", "style", "head", "title", "template"}


class Node:
    __slots__ = ("attrs", "children", "parent", "tag")

    def __init__(self, tag: str, attrs: dict[str, str] | None = None,
                 parent: Node | None = None):
        self.tag = tag
        self.attrs = attrs or {}
        self.children: list[Node | str] = []
        self.parent = parent

    # ------------------------------------------------------------ queries
    def classes(self) -> set[str]:
        return set(self.attrs.get("class", "").split())

    def types(self) -> set[str]:
        """The values of epub:type, which name the semantic role."""
        return set(self.attrs.get("epub:type", "").split())

    def style(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for part in self.attrs.get("style", "").split(";"):
            if ":" in part:
                key, value = part.split(":", 1)
                out[key.strip().lower()] = value.strip().lower()
        return out

    def iter(self):
        """Every element below this one, in document order, this one first."""
        yield self
        for child in self.children:
            if isinstance(child, Node):
                yield from child.iter()

    def find(self, *tags: str) -> Node | None:
        for node in self.iter():
            if node is not self and node.tag in tags:
                return node
        return None

    def findall(self, *tags: str) -> list[Node]:
        return [n for n in self.iter() if n is not self and n.tag in tags]

    def text(self) -> str:
        """All reading text below this element."""
        parts: list[str] = []

        def walk(node: Node) -> None:
            for child in node.children:
                if isinstance(child, str):
                    parts.append(child)
                elif child.tag not in HIDDEN:
                    walk(child)

        if self.tag not in HIDDEN:
            walk(self)
        return "".join(parts)

    def remove(self, child: Node) -> None:
        self.children = [c for c in self.children if c is not child]

    def __repr__(self) -> str:  # for test failures
        return f"<{self.tag} {self.attrs}>"


class _Builder(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Node("#document")
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        node = Node(tag, {k: (v or "") for k, v in attrs}, self.cur)
        self.cur.children.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_startendtag(self, tag, attrs):
        node = Node(tag, {k: (v or "") for k, v in attrs}, self.cur)
        self.cur.children.append(node)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        node = self.cur
        while node is not None and node.tag != tag:
            node = node.parent
        if node is not None and node.parent is not None:
            self.cur = node.parent

    def handle_data(self, data):
        if data:
            self.cur.children.append(data)


def parse(markup: str) -> Node:
    builder = _Builder()
    builder.feed(markup)
    builder.close()
    return builder.root


def body_of(document: Node) -> Node:
    return document.find("body") or document
