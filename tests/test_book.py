"""Parts, chapters and their heads."""
from __future__ import annotations

from press import dom
from press.book import Chapter, Part, display_title, split_part_title


def chapter(title: str) -> Chapter:
    return Chapter(title=title, href="x.xhtml", body=dom.parse("<body></body>"))


def test_split_part_title():
    assert split_part_title("Arc 1: Gestation") == ("Arc 1", "Gestation")
    assert split_part_title("Part 12 - The Road") == ("Part 12", "The Road")
    assert split_part_title("Arc 3 Agitation", "Arc 3") == ("Arc 3", "Agitation")
    assert split_part_title("Prologue") == ("", "Prologue")


def test_bare_chapter_number_gets_the_part_number():
    part = Part(index=1, label="Arc 1", title="Kindling")
    assert display_title(part, chapter("3")) == "1.3"
    assert display_title(part, chapter("Interlude")) == "Interlude"


def test_repeated_part_title_is_dropped_from_the_head():
    part = Part(index=4, label="Arc 4", title="Threshold")
    assert display_title(part, chapter("Threshold 4.2")) == "4.2"


def test_part_without_number_keeps_the_chapter_title():
    part = Part(index=6, label="Epilogue", title="Afterglow")
    assert display_title(part, chapter("2")) == "2"
