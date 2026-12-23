"""The series files: the cut into volumes and the checks on the source."""
from __future__ import annotations

from press import assemble, series as seriesmod
from press.book import Book, Part


def test_worm_series_file_is_consistent():
    series = seriesmod.load("worm")
    assert len(series.volumes) == 10
    assert len(series.expect_parts) == 31
    cuts = [v.parts for v in series.volumes]
    assert all(cuts)                       # each volume is cut by arcs
    covered = [n for first, last in filter(None, cuts) for n in range(first, last + 1)]
    assert covered == list(range(1, 32))
    assert [v.words for v in series.volumes] == [
        153000, 143000, 157000, 192000, 170000, 196000, 159000, 157000, 180000, 166000]


def test_worm_outline_gives_titles_and_ranges():
    series = seriesmod.load("worm")
    data = assemble.volume_data(series, seriesmod.outline(series))
    assert [d["roman"] for d in data] == ["I", "II", "III", "IV", "V", "VI", "VII",
                                          "VIII", "IX", "X"]
    assert data[0]["range"] == "Arcs 1\u20135"
    assert data[4]["range"] == "Arcs 15\u201316"
    assert data[9]["range"] == "Arcs 29\u2013Epilogue"
    # A volume takes the name of its first arc.
    firsts = [v.parts[0] for v in series.volumes if v.parts]
    assert [d["title"] for d in data] == [series.expect_parts[n - 1] for n in firsts]


def test_structure_check_passes_on_the_outline():
    series = seriesmod.load("worm")
    assert seriesmod.check_structure(series, seriesmod.outline(series)) == []


def test_structure_check_sees_a_wrong_source():
    series = seriesmod.load("worm")
    short = Book(title="x", creators=[], flat=False,
                 parts=[Part(index=i, label=f"Arc {i}", title=t)
                        for i, t in enumerate(series.expect_parts[:20], 1)])
    problems = seriesmod.check_structure(series, short)
    assert any("20 parts" in p for p in problems)
    renamed = seriesmod.outline(series)
    renamed.parts[2].title = "Something Else"
    problems = seriesmod.check_structure(series, renamed)
    assert any("part 3" in p for p in problems)


def test_part_labels_override_the_source():
    series = seriesmod.load("worm")
    book = seriesmod.outline(series)
    book.parts[30].label = "Arc 31"
    seriesmod.apply_labels(series, book)
    assert book.parts[30].label == "Epilogue"
    assert book.parts[0].label == "Arc 1"


def test_chapter_cut_range_text():
    series = seriesmod.load("demo")
    assert seriesmod.chapters_range_text(series, series.volumes[0]) == "Chapters 1\u201339"
