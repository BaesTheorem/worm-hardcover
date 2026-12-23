# Design

The design of the set: the page, the type, the parts of a volume, the jacket
and the binding. `tex/serialbook.cls` and `press/jacket.py` are the source of
each number here.

## Aim

Readers know a web serial as a long column on a screen, with a chapter number
at the top and an ornament between scenes. This design gives the serial the
page of a novel: a serif face at a book size, indents in place of blank lines,
and a new page for each chapter. It keeps the chapter numbers of the serial
("1.3") and the names of the arcs.

The ten spines make one picture on the shelf.

## Page

- Trim size: 6 x 9 in (432 x 648 pt).
- Type area: 315 pt wide, 36 lines of 14.5 pt.
- Inside margin: 72 pt (1 in). A glued block of 500 to 650 pages does not open
  flat, and a narrow inside margin puts the text in the curve.
- Outside margin: 45 pt. Upper margin: 62 pt to the first line.
- Running head 15 pt above the type area. Folio in the head, at the outside
  edge. A chapter opening has no head and has its folio at the foot.
- Pages are black on cream paper. No page has bleed.

## Type

- Text: EB Garamond 11.5 on 14.5 pt, with old-style figures. Microtype sets
  the protrusion and the font expansion.
- A paragraph has a 1.25 em indent and no blank line before it. The first
  paragraph after a head or a scene break has no indent.
  (`paragraphs = "block"` in a series file gives blank lines and no indents,
  as on the web.)
- Emphasis of the source stays as it is: italic, bold, underline, strike.
- Monospace: Inconsolata. Characters that EB Garamond does not have come from
  Libertinus Serif, STIX Two, New Computer Modern, FreeSerif and DejaVu
  Sans, in that sequence. DejaVu Sans supplies the emoticons as plain
  outlines. A missing character fails the build.
- Hyphens: on, but no hyphen in a word that starts with a capital letter.
  lua-widow-control removes widows and orphans.
- A line can end after a long dash between two words.

## Parts of a volume

| Page | Content |
| --- | --- |
| i | Half title: the title of the series |
| ii | The volumes of the set, with this volume marked |
| iii | Title page: series, volume numeral, volume title, range of arcs, author |
| iv | Notice: where the text comes from, who owns it, what this copy is |
| v | Contents: one line for each arc and one line for each chapter |
| 1 | First arc divider. Arabic page numbers start here |
| last | Colophon: the next volume, the typeface, the tools |

- An arc starts with a divider on a right page: the label in small capitals
  ("ARC 1") and the name of the arc below it. The back of the divider is
  empty.
- A chapter starts on a new page, 9 lines down: the name of the arc in small
  capitals, then the chapter number in large lining figures.
- A scene break is one small square in the center of a line. Each ornament of
  the source (a square, asterisks, a row of dashes, a rule) becomes this
  square. A paragraph that holds only a dash or an ellipsis is speech and
  stays as it is.
- Running heads: series title and volume numeral on the left page, arc and
  chapter on the right page.
- The contents list has one line for each arc and one line for each chapter,
  in one column. The first build of the Worm set had the chapters in three
  columns. The pick, made on 2026-12-23, is one column.
- The list has a measure of its own in the middle of the text block, so that
  a short label is near its page number. The measure is the widest line of
  the list (label, space, page number). It is not less than 62% of the text
  width and not more than the text width. A label that is too wide for the
  text width continues on a second line with an indent. The class finds the
  measure for each volume. Each of the ten Worm volumes gets the least
  measure (195 pt), so the ten lists are equal.
- A list that is too long for page v continues on page vi. The break is
  between two arcs, where the two pages are most equal. When no break between
  two arcs fits, the two pages fill in sequence. The first two chapters of an
  arc stay with the line of the arc, and its last two chapters stay together.
- The head of the list is 4 lines down. When a list is as much as 2 lines too
  long for its page, the head moves up and the list stays on that page.
- `toc_columns = 3` in the `[layout]` table of a series file puts the
  chapters of an arc in three columns. An arc with a label that is too wide
  for one of three columns gets two columns.
- A paragraph with forced line breaks is a group of lines (a sign, the head of
  a letter, a list of names). Its first line has no indent.
- The page count of a volume is an even number.

## Jacket

The jacket carries labels only: the title, the author, the volume numeral, the
volume title, the range of arcs, the names of the arcs in the volume (back
cover), the volumes of the set (front flap) and a notice that the book is one
private copy (back flap). It has no summary, no quotation and no picture of a
character or a scene.

Three directions are built. The pick, made on 2026-12-23, is Murmuration with
the facet mark. Monolith and Sector stay in the tool.

| | Murmuration | Monolith | Sector |
| --- | --- | --- | --- |
| Mood | A flock at dusk, seen from far away | One flat block of color | A bright instrument panel |
| Display type | TeX Gyre Heros Condensed Bold, capitals | Cormorant Garamond Medium | Montserrat ExtraBold |
| Text type | EB Garamond | Cormorant Garamond | Montserrat |
| Ground | `#0E1014` | `#1D2C7E` | one color for each volume |
| Accent | one color for each volume | white | white |
| Art | a flight path of small marks, different for each volume | none | a dial with ten sectors |
| Spines as a set | one band of marks crosses all ten | the numerals step down | ten colors in the order of the color circle |
| Reference | Penguin Clothbound Classics: one motif system across a shelf | Fitzcarraldo Editions | the Marber grid of 1960s Penguin crime covers |

Color tokens, the same names in each direction:

| Token | Use |
| --- | --- |
| `ground` | the full jacket |
| `ink` | titles and text |
| `dim` | second-level labels: author, ranges, heads of lists |
| `accent` | the volume numeral, the marked volume, the art |

The colors for the volumes come from OKLCH ramps, so that the steps look equal
and each color has the same lightness. Murmuration: lightness 0.80, chroma
0.12, hue 195° to 15° through blue and magenta. Sector: lightness 0.64, chroma
0.16, hue 28° to 140° through magenta and blue. The two ramps go around
yellow. No gradient, no shadow, no texture image: each mark is a vector shape,
and each line or face has one flat color.

### The marks of Murmuration

The theme has two marks. A series file selects one with `mark` in its
`[jacket]` table.

| | `facet` (the Worm set) | `stroke` |
| --- | --- | --- |
| Shape | a small solid with flat faces | a short line |
| Marks in the front flock | 7,600 | 7,200 |
| Length | 2.6 to 6.2 pt, and 8 to 30 pt for 4% of the marks | 2.0 to 5.2 pt |
| Color | the volume color and three steps of 6° of hue to each side | the volume color |

The facet is a long double pyramid on a girdle of four points: a splinter.
The tool gives each one its own proportions, turns it in space and draws the
faces that point at the viewer. One light at the top left gives each face
its tone. A face that the light does not touch has 36% of the full tone. A
face that points between the light and the viewer shines almost white. The
large fragments are the near ones, and the tool paints them last.

The thin layer of marks on the full jacket, the small figure on the back
cover and the band on the spines use the same solid.

The band on the spine does not stop at the two folds. Lulu's Book Creation
Guide (page 16) gives the position of the spine a variance of 0.125 in. A band
with a cut edge at the fold shows that edge when the printed spine is that far
to one side. Thus the band stays full for 0.125 in on the cover side of each
fold, and then it fades in the next 0.25 in. The fade ends in the safety
margin of the cover, before the live area.

The solid is this project's own geometry. As with the full jacket, it shows
no character, object or scene of the story.

Layout rules for all directions:

- All type stays inside the live areas of Lulu's template. The build measures
  the ink.
- A title that fits across the spine sits across it. A longer title reads from
  the top down.
- The back cover leaves the barcode area of the template empty.
- The smallest type is 6.5 pt, in capitals with wide spacing.

## Binding

- Lulu hardcover, linen wrap with dust jacket, US Trade.
- Interior: black and white standard, 60# cream paper.
- Jacket finish: matte.
- Linen and foil for the Worm set: black linen, white foil
  (`series/worm.toml`, table `[jacket]`).

## Open items

- No proof copy exists. Margins, type size and the colors of the jacket need a
  look at one printed volume before the other nine are ordered.
