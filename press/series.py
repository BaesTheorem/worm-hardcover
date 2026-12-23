"""Read a series file (series/<name>.toml) and cut a book into volumes."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .book import Book, Chapter, Part

ROOT = Path(__file__).resolve().parent.parent
ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI",
         "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX"]


@dataclass
class Volume:
    number: int
    parts: tuple[int, int] | None        # first and last part, from 1
    chapters: tuple[int, int] | None     # first and last chapter, from 1
    title: str = ""
    words: int = 0                       # a count from another source, for estimates

    @property
    def roman(self) -> str:
        return ROMAN[self.number] if self.number < len(ROMAN) else str(self.number)


@dataclass
class Series:
    name: str
    path: Path
    title: str
    author: str
    source: str                 # EPUB path, relative to the repository
    part_word: str              # "Arc"
    volumes: list[Volume]
    skip: list[str] = field(default_factory=list)
    drop_types: list[str] = field(default_factory=list)
    expect_parts: list[str] = field(default_factory=list)
    part_labels: dict[str, str] = field(default_factory=dict)   # "31" -> "Epilogue"
    notice: list[str] = field(default_factory=list)
    rights: str = ""
    source_note: str = ""
    volume_title_rule: str = "first-part"   # or "none"
    layout: dict = field(default_factory=dict)
    jacket: dict = field(default_factory=dict)
    raw: dict = field(default_factory=dict)

    def source_path(self) -> Path:
        return (ROOT / self.source).resolve()


def load(name: str) -> Series:
    path = Path(name)
    if not path.suffix:
        path = ROOT / "series" / f"{name}.toml"
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    head = data.get("series", {})
    volumes = []
    for n, v in enumerate(data.get("volume", []), 1):
        parts = tuple(v["parts"]) if "parts" in v else None
        chapters = tuple(v["chapters"]) if "chapters" in v else None
        if (parts is None) == (chapters is None):
            raise ValueError(f"{path}: volume {n} needs 'parts' or 'chapters', not both")
        volumes.append(Volume(number=v.get("number", n), parts=parts, chapters=chapters,
                              title=v.get("title", ""), words=v.get("words", 0)))
    return Series(
        name=path.stem, path=path,
        title=head["title"], author=head["author"],
        source=head.get("source", f"source/{path.stem}.epub"),
        part_word=head.get("part_word", "Part"),
        volumes=volumes,
        skip=head.get("skip", []),
        drop_types=head.get("drop_types", []),
        expect_parts=head.get("expect_parts", []),
        part_labels={str(k): str(v) for k, v in head.get("part_labels", {}).items()},
        notice=head.get("notice", []),
        rights=head.get("rights", ""),
        source_note=head.get("source_note", ""),
        volume_title_rule=head.get("volume_title_rule", "first-part"),
        layout=data.get("layout", {}),
        jacket=data.get("jacket", {}),
        raw=data,
    )


def apply_labels(series: Series, book: Book) -> None:
    """Give a part the label of the series file, when the file names one. The
    label of the source stays for all other parts."""
    for part in book.parts:
        label = series.part_labels.get(str(part.index))
        if label is not None:
            part.label = label


def outline(series: Series) -> Book:
    """The parts of the book as the series file names them, with no chapters.
    A jacket or a price estimate uses the outline when the source is not
    there."""
    parts = [Part(index=i, label=series.part_labels.get(str(i), f"{series.part_word} {i}"),
                  title=title)
             for i, title in enumerate(series.expect_parts, 1)]
    return Book(title=series.title, creators=[series.author], parts=parts, flat=not parts)


def check_structure(series: Series, book: Book) -> list[str]:
    """Problems that stop a build: the source is not the book that the series
    file describes."""
    problems = []
    if series.expect_parts:
        found = [p.title for p in book.parts]
        if len(found) != len(series.expect_parts):
            problems.append(f"the source has {len(found)} parts, the series file "
                            f"expects {len(series.expect_parts)}")
        for i, (want, got) in enumerate(zip(series.expect_parts, found, strict=False), 1):
            if want.lower() != got.lower():
                problems.append(f"part {i} is '{got}', the series file expects '{want}'")
                if len(problems) > 6:
                    break
    last_part = len(book.parts)
    last_chapter = len(book.chapters())
    covered_parts: list[int] = []
    covered_chapters: list[int] = []
    for v in series.volumes:
        if v.parts:
            a, b = v.parts
            if not (1 <= a <= b <= last_part):
                problems.append(f"volume {v.number}: parts {a} to {b} are not in the "
                                f"source (it has {last_part})")
            covered_parts.extend(range(a, b + 1))
        if v.chapters:
            a, b = v.chapters
            if not (1 <= a <= b <= last_chapter):
                problems.append(f"volume {v.number}: chapters {a} to {b} are not in "
                                f"the source (it has {last_chapter})")
            covered_chapters.extend(range(a, b + 1))
    if covered_parts and sorted(covered_parts) != list(range(1, last_part + 1)):
        problems.append("the volumes do not use each part of the source one time")
    if covered_chapters and sorted(covered_chapters) != list(range(1, last_chapter + 1)):
        problems.append("the volumes do not use each chapter of the source one time")
    return problems


def cut(series: Series, book: Book, volume: Volume) -> list[Part]:
    """The parts of one volume, each with the chapters that belong to it."""
    if volume.parts:
        a, b = volume.parts
        return [p for p in book.parts if a <= p.index <= b]
    if volume.chapters is None:
        raise ValueError(f"volume {volume.number} has no parts and no chapters")
    a, b = volume.chapters
    out = []
    for part in book.parts:
        chosen: list[Chapter] = [c for c in part.chapters if a <= c.number <= b]
        if chosen:
            out.append(Part(index=part.index, label=part.label, title=part.title,
                            chapters=chosen))
    return out


def volume_title(series: Series, volume: Volume, parts: list[Part]) -> str:
    if volume.title:
        return volume.title
    if series.volume_title_rule == "first-part" and parts and parts[0].title:
        return parts[0].title
    return ""


def parts_range_text(series: Series, parts: list[Part]) -> str:
    """'Arcs 1–5', from the labels of the source."""
    labels = [p.label for p in parts if p.label]
    if not labels:
        return ""
    if len(labels) == 1:
        return labels[0]
    first, last = labels[0].split(), labels[-1].split()
    # "Arc 29" and "Epilogue" give "Arcs 29–Epilogue".
    head = f"{first[0]}s {first[-1]}" if len(first) == 2 else labels[0]
    return f"{head}\u2013{last[-1]}"


def chapters_range_text(series: Series, volume: Volume) -> str:
    """'Chapters 1–39', for a volume that the series file cuts by chapter."""
    if not volume.chapters:
        return ""
    a, b = volume.chapters
    return f"Chapters {a}\u2013{b}" if a != b else f"Chapter {a}"
