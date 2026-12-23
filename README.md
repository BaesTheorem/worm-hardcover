# worm-hardcover

A book design and a build tool for one private hardcover set of *Worm*, the web
serial by Wildbow: ten volumes, 6 x 9 in, linen wrap with a dust jacket,
printed by Lulu.

This repository holds the design and the build tool. One file,
`series/worm.toml`, describes the cut into ten volumes. The text of Worm is
not here: it comes from an EPUB that you supply. The tool also works for other
long books that you have as an EPUB.

![Ten spines on a shelf](docs/shelf-print.png)

## The text

Worm is the work of its author, and the author holds the copyright. The
author's [FAQ](https://parahumans.wordpress.com/f-a-q/) says that the author
hopes to publish and sell the story. It also says that the author does not
give out e-book copies and does not want to help fan-made copies spread. This
repository follows that:

- It holds no text of the serial and no summary of it.
- It has no downloader for the serial.
- It holds no built book. The `source/` and `build/` folders are not tracked.
- The jackets use original abstract art and labels only: title, author, volume
  number, names of arcs. They have no art from other persons and no picture of
  a character or a scene.

To make your own copy, put your EPUB of the serial at `source/worm.epub`. The
tool checks that the file has the 31 arcs that `series/worm.toml` names before
it builds. Print one copy for your shelf. Do not sell a copy and do not give
out the files. The serial is free to read at
<https://parahumans.wordpress.com>. If the author publishes an edition, buy
that edition.

This project has no connection to the author.

## What you get

| Tool | Result |
| --- | --- |
| `bin/build <series>` | One interior PDF for each volume, checked against Lulu's limits |
| `bin/check-text <series>` | A count that shows each PDF has the same letters and digits as the source |
| `bin/build-jacket <series>` | One dust jacket PDF for each volume, at the size of Lulu's template |
| `bin/shelf <series>` | Pictures of all spines side by side, of all front covers, and of one cover close up |
| `bin/spread <series> --page P` | A picture of two facing pages |
| `bin/price <series>` | Lulu's print cost for each volume |
| `bin/fetch-demo`, `bin/make-fixture` | The two test books |

A series is a file in `series/`: `worm` (ten volumes), `demo` (a public-domain
novel in three volumes) and `fixture` (a synthetic serial of random words).
All pictures of pages in this repository come from `demo` and `fixture`.

## The ten volumes

The cut comes from a reader who printed a set in 2024 and
[showed it on r/Parahumans](https://www.reddit.com/r/Parahumans/comments/1cz1i1h/).
The page counts come from one build on 2026-12-23, and the costs come from
Lulu's price service on that day. A different EPUB of the serial can give
counts that are a small number of pages different.

| Volume | Arcs | Words | Pages | Lulu cost |
| --- | --- | --- | --- | --- |
| I | 1 to 5 | 155,458 | 440 | $25.99 |
| II | 6 to 8 | 142,955 | 400 | $24.99 |
| III | 9 to 11 | 156,636 | 438 | $25.94 |
| IV | 12 to 14 | 191,519 | 546 | $28.64 |
| V | 15 to 16 | 170,182 | 488 | $27.19 |
| VI | 17 to 19 | 196,169 | 584 | $29.59 |
| VII | 20 to 22 | 158,662 | 464 | $26.59 |
| VIII | 23 to 25 | 156,864 | 468 | $26.69 |
| IX | 26 to 28 | 179,639 | 552 | $28.79 |
| X | 29 to the epilogue | 173,873 | 522 | $28.04 |
| Total | | 1,681,957 | 4,902 | $272.45 |

Lulu's limit for this binding is 800 pages, so each volume has room. Shipping
and tax are not in the table. By default a volume takes the name of its first
arc. To give a volume a different name, add `title = "..."` to its entry in
`series/worm.toml`.

## Build

For the demonstration set, no file from you is necessary:

    bin/fetch-demo            # a public-domain novel from Standard Ebooks
    bin/build demo            # three interior PDFs
    bin/check-text demo       # compare each PDF with the source
    bin/build-jacket demo     # three jackets
    bin/shelf demo            # pictures of the set

For Worm, supply the EPUB first:

    cp /path/to/your/worm.epub source/worm.epub
    bin/build worm
    bin/check-text worm
    bin/build-jacket worm
    bin/shelf worm
    bin/price worm

Build all interiors before the jackets. The width of a spine comes from the
page count of its volume, and the band on the spines runs through the full
set.

`bin/build worm --size 11/14/37` sets a different type size, leading and
number of lines. `bin/build-jacket worm --theme monolith` uses a different
jacket design, and `--mark stroke` uses the other mark of the murmuration
design. `--guides` draws the trim lines, the folds and the live areas.

## The design

[DESIGN.md](DESIGN.md) has the full specification.

The interior is EB Garamond 11.5 on 14.5 pt, with 36 lines on a 6 x 9 in
page. The inside margin is 1 in, because a thick book does not open flat. Each
arc starts with a divider on a right page. Each chapter starts on a new page.
The contents list has one line for each chapter, in one column. With
`toc_columns = 3` in the `[layout]` table of a series file, the chapters of an
arc are in three columns.

![A chapter opening](docs/spread-serial-opening.png)
![Two pages of text](docs/spread-text.png)
![The contents list](docs/spread-contents.png)

There are three jacket designs. Each one is built for all ten volumes. The
Worm set uses Murmuration with the facet mark.

### Murmuration (the default)

A dark ground, one color for each volume, and a flight path made of small
marks. A band of the same marks crosses all ten spines. The picture at the top
of this file shows the spines.

The design has two marks. With `facet`, each mark is a small solid with flat
faces, a splinter, and one light gives each face its tone. Most of the
fragments are 1 to 2 mm long. Four in each hundred are 3 to 10 mm long.

![Murmuration fronts with the facet mark](docs/fronts-murmuration-facet.png)

The small group of marks at the left edge of each front cover is the band of
the spine. The band continues on the cover side of the fold and then fades,
because Lulu gives the position of the spine a variance of 0.125 in.

This piece of the first cover is 3.2 in wide:

![A piece of one cover](docs/detail-murmuration-facet.png)

With `stroke`, each mark is a short line:

![Murmuration fronts with the stroke mark](docs/fronts-murmuration.png)

### Monolith

One blue and white serif type, with no art. The numerals go down one step with
each spine.

![Monolith spines](docs/shelf-monolith.png)
![Monolith fronts](docs/fronts-monolith.png)

### Sector

One color for each volume and a dial with ten sectors. Volume *n* has *n*
sectors full.

![Sector spines](docs/shelf-sector.png)
![Sector fronts](docs/fronts-sector.png)

### A full jacket

This is the jacket of the first Worm volume, flat, at the spine width of its
440 pages:

![The jacket of volume I](docs/jacket-flat-print.png)

This is the jacket of the second demonstration volume, with the lines of
Lulu's template drawn on it:

![A jacket with guides](docs/jacket-guides.png)

## Checks

`bin/build` runs LuaLaTeX until the page numbers are stable. Then it checks
each PDF:

- 24 to 800 pages, and an even number of pages
- each page is 432 x 648 pt (6 x 9 in)
- all fonts are embedded
- the log has no LaTeX error, no reference without a target and no missing
  character
- no line is more than 2 pt wider than the type area

Before it builds, it compares the source with the series file. A source with
a missing arc or with an arc of a different name stops the build.

`bin/check-text` answers one question: did the layout drop a word, print a
word two times, or print an incorrect character? It reads the source with a
function that shares no code with the LaTeX converter. It reads the PDF with
`pdftotext`, without the running heads and the page numbers. Then it counts
each letter and each digit. The two counts must be the same. With one page
left out (`--omit-page 20`), the check fails and shows the letters that are
missing. That control shows that the check can fail.

`bin/build-jacket` gets Lulu's template for the page count and reads the
positions of the flaps, the covers and the spine from it. Then it checks the
jacket:

- one page, at the size of the template
- all fonts are embedded, and no character is missing
- all type is inside the live areas of the template. The tool sets the type
  alone, in black on white, and looks at the pixels. Ink outside a live area
  fails the check.

Results on the test books (2026-12-23):

| Book | Volumes | Pages | Letters and digits compared | Result |
| --- | --- | --- | --- | --- |
| `demo` | 3 | 458, 478, 376 | 2,018,428 | all checks pass |
| `fixture` | 2 | 68, 72 | 110,308 | all checks pass |

The Worm build of the same day has 4,902 pages in ten volumes. Each volume
passes the seven checks, and the text check compared 7,248,169 letters and
digits with the source and found no difference. The ten jackets pass their
checks at the spine widths of Lulu's templates.

`pytest` runs 68 tests. The slow ones build the fixture from its EPUB to
checked PDFs and jackets, and they set eight contents lists of different
lengths. They include the two controls: a missing page must fail the text
check, and type outside a live area must fail the jacket check. `pytest -m "not slow"` runs the 50 fast tests. The tests of the facet
mark show that the faces of a fragment fill its outline. They also show that
no fragment is in a position that the type uses.

## Lulu

The product is the hardcover "Linen Wrap" with a dust jacket, US Trade
(6 x 9 in), black and white standard, 60# cream paper. These numbers come from
Lulu's price service and from its jacket template on 2026-12-23.

- Page count: 24 to 800.
- Print cost for one copy: $26.99 at 480 pages, $28.99 at 560 pages, $32.49
  at 700 pages. That is $14.99 for each book plus $0.025 for each page.
- Jacket file: (19.75 in + spine width) x 9.75 in, with 0.25 in of bleed on
  each side. The template names each flap 3.25 x 9 in and each cover
  6.25 x 9.25 in.
- Live areas: 2.25 x 8.25 in on a flap, 5.125 x 8.25 in on a cover.
- Spine width: 1.375 in at 480 pages, 1.556 in at 560 pages, 1.875 in at
  700 pages.
- Linen colors: black, forest, gray, navy, red, tan. Foil colors: black, gold,
  white. The `[jacket]` table of a series file names the two colors. They do
  not change the price.

## Order a copy from Lulu

These steps come from Lulu's help pages and from the measurements above. No
order has confirmed them, and the names in Lulu's form can be different.

1. Build one volume and its jacket. Make sure that all checks show `ok`.
2. Sign in at <https://www.lulu.com> and start a new print book project.
3. Select the goal that prints the book for you only. The project then stays
   private. The book needs no ISBN.
4. Upload the interior PDF. Lulu shows the page count. It must be the count
   that `bin/build` printed.
5. Select the book options: US Trade (6 x 9 in), black and white standard,
   60# cream, hardcover linen wrap with dust jacket, and the linen and foil
   colors of your series file.
6. Write the foil text for the spine when the form asks for it.
7. Upload the jacket PDF as one cover file. Lulu must show the spine width
   that `bin/build-jacket` printed and must accept the dimensions.
8. Examine Lulu's preview of the interior and the jacket.
9. Order one copy of one volume as a proof. Read the proof before you order
   the other volumes.

A jacket with `estimate` in its file name is not for print. Its spine has the
width of an estimated page count (345 words for each page, the mean of 13
built volumes).

## Requirements

- Python 3.11 or a subsequent version. The tool uses the standard library
  only. The tests use `pytest`.
- LuaLaTeX from TeX Live 2026. TinyTeX is sufficient with these packages
  added: `memoir fontspec microtype lua-ul lua-widow-control luaotfload
  etoolbox geometry pgf ebgaramond tex-gyre cormorantgaramond montserrat
  inconsolata libertinus-fonts stix2-otf newcomputermodern gnu-freefont
  dejavu`.
- poppler (`pdfinfo`, `pdffonts`, `pdftotext`, `pdftoppm`) and `qpdf`.

The scripts add `~/Library/TinyTeX/bin/universal-darwin` to the path when that
folder is there.

## Use it for a different book

Copy `series/demo.toml` and change it. A series file gives the title, the
author, the path of the EPUB, the notice for the copyright page, and the
volumes. For a book with a contents list of two levels, a volume is a range of
parts (`parts = [1, 5]`). For a book with a flat contents list, a volume is a
range of chapters (`chapters = [1, 39]`). `expect_parts` holds the names of
the parts, and the build stops when the source does not have them.

The converter keeps each text node of the source. An element that it does
not know becomes a plain container, and the build report counts it. Images
are left out and counted.

## Files

- `press/`: the EPUB reader, the LaTeX converter, the series reader, the
  jacket art and the jacket type.
- `tex/serialbook.cls`: the book class (memoir, LuaLaTeX).
- `series/`: one file for each book.
- `tests/`: the tests.
- `docs/`: the pictures in this file.

## Credits

- The cut into ten volumes and the plan to print at Lulu come from the
  r/Parahumans thread linked above. This project uses none of that reader's
  files or covers.
- The demonstration text is *The Count of Monte Cristo* in the
  [Standard Ebooks](https://standardebooks.org) edition, which is in the
  public domain.
- Fonts, all from TeX Live: EB Garamond (Georg Duffner and Octavio Pardo),
  TeX Gyre Heros (GUST), Cormorant Garamond (Christian Thalmann), Montserrat
  (Julieta Ulanovsky).

The code and the design are under the MIT license. See [LICENSE](LICENSE). The
license does not apply to a text that you build with the tool.
