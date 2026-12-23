"""Turn an EPUB into parts (for a serial: arcs) and chapters.

A part is an entry of the contents list that has entries below it. A book with
a flat contents list has one part with no title, and its volumes are cut by
chapter number.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import dom
from .epub import Epub, NavItem

HEADINGS = ("h1", "h2", "h3", "h4", "h5", "h6")
PART_WORDS = r"(?:Arc|Part|Book|Volume|Act|Section)"


@dataclass
class Chapter:
    title: str               # as the contents list of the EPUB shows it
    href: str
    body: dom.Node           # the document body, without its title heading
    number: int = 0          # position in the whole book, from 1


@dataclass
class Part:
    index: int               # position in the book, from 1
    label: str               # "Arc 1"; empty when the source gives no label
    title: str               # "Gestation"
    chapters: list[Chapter] = field(default_factory=list)


@dataclass
class Book:
    title: str
    creators: list[str]
    parts: list[Part]
    flat: bool               # True when the contents list has one level
    skipped: list[str] = field(default_factory=list)

    def chapters(self) -> list[Chapter]:
        return [c for p in self.parts for c in p.chapters]


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\u00a0", " ")).strip()


def split_part_title(text: str, label_node_text: str = "") -> tuple[str, str]:
    """'Arc 1: Gestation' -> ('Arc 1', 'Gestation')."""
    text = _clean(text)
    if label_node_text:
        label = _clean(label_node_text)
        rest = _clean(text[len(label):]) if text.startswith(label) else text
        return label, rest.lstrip(":.–—- ").strip()
    m = re.match(r"^(" + PART_WORDS + r"\s+[\w½]+)\s*[:.–—-]?\s*(.*)$", text, re.IGNORECASE)
    if m:
        return m.group(1), m.group(2).strip()
    return "", text


def strip_title_heading(body: dom.Node) -> str:
    """Remove the first heading of a chapter document and return its text.

    The heading is taken only when no reading text comes before it. A heading
    inside <header> or <hgroup> takes that wrapper with it.
    """
    seen_text = False

    def first_heading(node: dom.Node):
        nonlocal seen_text
        for child in node.children:
            if isinstance(child, str):
                if child.strip():
                    seen_text = True
                continue
            if seen_text:
                return None
            if child.tag in HEADINGS or child.tag == "hgroup":
                return child
            found = first_heading(child)
            if found is not None or seen_text:
                return found
        return None

    heading = first_heading(body)
    if heading is None:
        return ""
    target = heading
    while target.parent is not None and target.parent.tag in ("header", "hgroup"):
        target = target.parent
    text = _clean(heading.text())
    if target.parent is not None:
        target.parent.remove(target)
    return text


def load(epub: Epub, skip: list[str] | None = None) -> Book:
    """Read the structure. `skip` holds regular expressions; a contents entry
    whose title or file name matches one is left out (title page, imprint)."""
    patterns = [re.compile(p, re.IGNORECASE) for p in (skip or [])]
    skipped: list[str] = []

    def wanted(item: NavItem) -> bool:
        name = item.href.rsplit("/", 1)[-1]
        if any(p.search(item.title) or p.search(name) for p in patterns):
            skipped.append(item.title or name)
            return False
        return bool(item.href)

    def chapter_from(item: NavItem) -> Chapter:
        body = dom.body_of(epub.document(item.href))
        heading = strip_title_heading(body)
        return Chapter(title=item.title or heading, href=item.href, body=body)

    nav = epub.nav
    flat = not any(item.children for item in nav)
    parts: list[Part] = []
    if flat:
        part = Part(index=1, label="", title="")
        seen: set[str] = set()
        for item in nav:
            if wanted(item) and item.href not in seen:
                seen.add(item.href)
                part.chapters.append(chapter_from(item))
        parts.append(part)
    else:
        loose: Part | None = None
        for item in nav:
            if item.children:
                loose = None
                label_text = ""
                if item.href:
                    doc = epub.document(item.href)
                    label_node = next((n for n in doc.iter()
                                       if "arc-label" in n.classes()), None)
                    if label_node is not None:
                        label_text = label_node.text()
                label, title = split_part_title(item.title, label_text)
                part = Part(index=len(parts) + 1, label=label, title=title)
                seen = {item.href}
                for child in item.children:
                    if wanted(child) and child.href not in seen:
                        seen.add(child.href)
                        part.chapters.append(chapter_from(child))
                parts.append(part)
            elif wanted(item):
                # An entry with nothing below it, between the parts: front or
                # back matter. It is kept as a part of its own with no label.
                if loose is None:
                    loose = Part(index=len(parts) + 1, label="", title="")
                    parts.append(loose)
                loose.chapters.append(chapter_from(item))
    parts = [p for p in parts if p.chapters]
    for i, part in enumerate(parts, 1):
        part.index = i
    for n, chapter in enumerate((c for p in parts for c in p.chapters), 1):
        chapter.number = n
    return Book(title=epub.title, creators=epub.creators, parts=parts, flat=flat,
                skipped=skipped)


def display_title(part: Part, chapter: Chapter) -> str:
    """The chapter head. A bare number gets the number of its part in front:
    chapter '3' of 'Arc 1' shows as '1.3'. A title that repeats the title of
    the part loses that word: 'Gestation 1.3' shows as '1.3'."""
    title = _clean(chapter.title)
    if part.title and title.lower().startswith(part.title.lower() + " "):
        title = title[len(part.title):].strip()
    part_number = re.search(r"(\d+)\s*$", part.label)
    if part_number and re.fullmatch(r"\d+", title):
        return f"{part_number.group(1)}.{title}"
    return title
