% serialbook.cls
% Book class for long serial fiction in volumes: a 6 x 9 in hardcover page.
% Build with LuaLaTeX. DESIGN.md records the page and the type.
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{serialbook}[2026/12/23 v1.0 Serial fiction in volumes, 6 x 9 in]
\LoadClass[10pt,twoside,openany]{memoir}

\RequirePackage{etoolbox}
\RequirePackage{fontspec}
\RequirePackage{multicol}
\RequirePackage{microtype}
\RequirePackage{lua-ul}

% ---------------------------------------------------------------- type sizes
% \serial@pt body size, \serial@bl leading, \serial@lines lines on a page.
% For another size: \def\serialpt{..}\def\serialbl{..}\def\seriallines{..}
% before \documentclass. bin/build writes these from the series file.
\newcommand*\serial@pt{11.5}
\newcommand*\serial@bl{14.5}
\newcommand*\serial@lines{36}
\ifdefined\serialpt \let\serial@pt\serialpt \fi
\ifdefined\serialbl \let\serial@bl\serialbl \fi
\ifdefined\seriallines \let\serial@lines\seriallines \fi
\providecommand*\serialparstyle{indent}   % or: block
\providecommand*\serialtoccolumns{3}

\newcommand*\serial@fs[3]{% #1 size command, #2 size factor, #3 leading factor
  \@setfontsize#1{\fpeval{round(#2*\serial@pt,2)}}{\fpeval{round(#3*\serial@bl,2)}}}
\renewcommand\normalsize{\@setfontsize\normalsize{\serial@pt}{\serial@bl}%
  \let\@listi\@listI}
\normalsize
% \small and \footnotesize keep the leading of the text, so that a page with
% small type has the same lines as the page next to it.
\renewcommand\small{\serial@fs\small{0.92}{1}}
\renewcommand\footnotesize{\serial@fs\footnotesize{0.84}{0.86}}
\renewcommand\scriptsize{\serial@fs\scriptsize{0.74}{0.76}}
\renewcommand\tiny{\serial@fs\tiny{0.62}{0.66}}
\renewcommand\large{\serial@fs\large{1.2}{1.2}}
\renewcommand\Large{\serial@fs\Large{1.5}{1.4}}
\renewcommand\LARGE{\serial@fs\LARGE{2.0}{2.0}}
\renewcommand\huge{\serial@fs\huge{2.6}{2.4}}
\renewcommand\Huge{\serial@fs\Huge{3.4}{3.0}}

% --------------------------------------------------------------- page layout
% Trim 6 x 9 in (432 x 648 pt). Lulu asks for a 0.5 in safety margin. The
% inside margin is 1 in, because a glued block of 500 to 700 pages takes
% part of the page into the spine.
\setstocksize{9in}{6in}
\settrimmedsize{\stockheight}{\stockwidth}{*}
\settrims{0pt}{0pt}
\settypeblocksize{\dimexpr\serial@lines\baselineskip\relax}{315pt}{*}
\setlrmargins{72pt}{*}{*}
\setulmargins{62pt}{*}{*}
\setheadfoot{\baselineskip}{24pt}
\setheaderspaces{*}{15pt}{*}
\checkandfixthelayout[lines]
\frenchspacing
\flushbottom

% --------------------------------------------------------------------- fonts
\directlua{dofile(assert(kpse.find_file('serialbook.lua', 'tex')))}
\newcommand*\serial@garamond[2]{%
  #1{EBGaramond}[Extension=.otf,UprightFont=*-Regular,ItalicFont=*-Italic,
    BoldFont=*-Bold,BoldItalicFont=*-BoldItalic,
    RawFeature={fallback=serialfallback},#2]}
\serial@garamond{\setmainfont}{Numbers={OldStyle,Proportional},RawFeature=+serialone}
\serial@garamond{\newfontfamily\seriallining}{Numbers={Lining,Proportional}}
\setmonofont{Inconsolatazi4}[Extension=.otf,UprightFont=*-Regular,
  BoldFont=*-Bold,Scale=MatchLowercase,Ligatures={NoCommon,NoRequired}]

\microtypesetup{protrusion=true,expansion=true,stretch=15,shrink=15,
  tracking=true}
% Capitals with space between the letters, in lining figures.
\newcommand*\serialcaps[1]{{\seriallining\textls[110]{\MakeUppercase{#1}}}}

% ------------------------------------------------------------ line breaking
\tolerance=500
\emergencystretch=3em
\hyphenpenalty=50
\doublehyphendemerits=20000
\finalhyphendemerits=20000
\lefthyphenmin=2
\righthyphenmin=3
% A word that starts with a capital does not hyphenate: names stay whole.
\uchyph=0

\def\serial@block{block}
\ifx\serialparstyle\serial@block
  \setlength{\parindent}{0pt}
  \setlength{\parskip}{0.5\baselineskip plus 1pt}
\else
  \setlength{\parindent}{1.25em}
  \setlength{\parskip}{0pt}
\fi

% lua-widow-control makes one paragraph of a page a line longer when the page
% break leaves a single line at the top or the bottom of a page.
\RequirePackage{lua-widow-control}
\lwcsetup{balanced}

% ---------------------------------------------------------------- volume data
% bin/build defines these before \begin{document}.
\providecommand*\SeriesTitle{}
\providecommand*\SeriesAuthor{}
\providecommand*\VolumeRoman{}
\providecommand*\VolumeTitle{}
\providecommand*\VolumeRange{}
\providecommand*\VolumeWord{Volume}
\providecommand\SeriesList{}
\providecommand\NoticeText{}
\providecommand\ColophonText{}

% ---------------------------------------------------------------- page styles
\newcommand*\serial@headfont{\small}
\makepagestyle{serial}
\makeevenhead{serial}{\serial@headfont\seriallining\thepage}%
  {\serial@headfont\serialcaps{\SeriesTitle}%
   \ifdefempty{\VolumeRoman}{}{\enspace\textperiodcentered\enspace
     \serialcaps{\VolumeRoman}}}{}
\makeoddhead{serial}{}{\serial@headfont\itshape\rightmark}%
  {\serial@headfont\seriallining\thepage}
\makepagestyle{serialopen}
\makeevenfoot{serialopen}{}{\serial@headfont\seriallining\thepage}{}
\makeoddfoot{serialopen}{}{\serial@headfont\seriallining\thepage}{}
\pagestyle{serial}
\aliaspagestyle{chapter}{serialopen}
\aliaspagestyle{plain}{serialopen}

% ------------------------------------------------------------------ ornament
\newcommand*\serialornament{\raisebox{0.22ex}{\rule{0.4em}{0.4em}}}

% ------------------------------------------------------------- front matter
\newcommand*\serial@display[1]{{\seriallining\textls[160]{\MakeUppercase{#1}}}}
% One line of the list of volumes: number, title, range, 1 for this volume.
\newcommand*\serieslistitem[4]{%
  \noindent\hfil\hbox to 0.8\linewidth{%
    \hbox to 1.6em{\ifnum#4=1 \serialornament\fi\hfil}%
    \hbox to 3em{\seriallining\textls[110]{#1}\hfil}%
    \ifnum#4=1 \itshape\fi #2\hfil
    {\upshape\small\seriallining #3}}\hfil\par
  \vskip 0.5\baselineskip}
\newcommand\frontpages{%
  \pagenumbering{roman}\pagestyle{empty}%
  % i: half title
  \null\vskip 10\baselineskip
  {\centering\Large\serial@display{\SeriesTitle}\par}
  \clearpage
  % ii: the volumes
  \ifdefempty{\SeriesList}{\null}{%
    \null\vskip 6\baselineskip
    {\centering\small\serialcaps{The volumes}\par}
    \vskip 2\baselineskip
    \SeriesList}
  \clearpage
  % iii: title
  \null\vskip 7\baselineskip
  {\centering
   {\Huge\serial@display{\SeriesTitle}\par}
   \vskip 2.2\baselineskip
   \ifdefempty{\VolumeRoman}{}{%
     {\large\serialcaps{\VolumeWord\ \VolumeRoman}\par}\vskip 0.8\baselineskip}
   \ifdefempty{\VolumeTitle}{}{{\LARGE\itshape\VolumeTitle\par}\vskip 0.6\baselineskip}
   \ifdefempty{\VolumeRange}{}{{\small\serialcaps{\VolumeRange}\par}}
   \vfill
   {\large\serialcaps{\SeriesAuthor}\par}
   \vskip 2\baselineskip}
  \clearpage
  % iv: notice
  \null\vfill
  {\small\parindent\z@\raggedright\NoticeText\par}
  \clearpage
  % v: contents
  \serial@contents
  \cleartorecto
  % bin/check-text reads the number of pages before the body from this file.
  \immediate\openout\serial@frontfile=\jobname.frontpages
  \immediate\write\serial@frontfile{\the\ReadonlyShipoutCounter}%
  \immediate\closeout\serial@frontfile
  \pagenumbering{arabic}\pagestyle{serial}}
\newwrite\serial@frontfile

\newcommand\tocpart[3]{% label, title, page
  \par\addvspace{0.9\baselineskip}\needspace{3\baselineskip}%
  \noindent\ifblank{#1}{}{{\small\serialcaps{#1}}\ifblank{#2}{}{\enspace\textperiodcentered\enspace}}%
  {\itshape #2}\hfill{\seriallining #3}\par
  \vskip 0.25\baselineskip}
% One chapter of the contents. A label that is too long for its column goes to
% a second line with an indent. The lines are not justified, a label has no
% hyphens, and the lines of one entry stay in one column.
\newcommand\tocchap[2]{% title, page
  {\small\leftskip 1em\rightskip 2.2em plus 1fil\relax\parfillskip -\rightskip
   \hyphenpenalty\@M\exhyphenpenalty\@M\interlinepenalty\@M
   \noindent\hskip-1em\ignorespaces #1\nobreak\hfill
   \hbox to 2.2em{\hfil\seriallining #2}\par}}
\newcommand\serial@contents{%
  \null\vskip 4\baselineskip
  {\centering\small\serialcaps{Contents}\par}
  \vskip 1.6\baselineskip
  % The file is read here without \@starttoc. \@starttoc reads it in a group
  % of its own, and that group would end before the last columns do.
  \begingroup\parindent\z@\raggedbottom\makeatletter
  \@input{\jobname.toc}\serial@flushtoc
  \if@filesw
    \newwrite\tf@toc
    \immediate\openout\tf@toc\jobname.toc\relax
  \fi
  \endgroup}
% The chapters of one part run in columns. The class keeps the entries of a
% part until the part ends, and measures the widest label. Then it sets them
% in \serialtoccolumns columns, or in a smaller number of columns (not less
% than two) when the widest label does not fit on one line of a column.
\newdimen\serial@tocwide
\newcount\serial@toccols
\newcommand\serial@tocpending{}
\newcommand\serial@pickcols{%
  \serial@toccols=\serialtoccolumns\relax
  \begingroup\small\xdef\serial@tocroom{\the\dimexpr 3em\relax}\endgroup
  \serial@trycols}
\newcommand\serial@trycols{%
  \ifnum\serial@toccols>2
    \@tempdimb=\dimexpr(\textwidth-\columnsep*\numexpr\serial@toccols-1\relax)%
      /\serial@toccols-\serial@tocroom\relax
    \ifdim\serial@tocwide>\@tempdimb
      \advance\serial@toccols\m@ne
      \expandafter\expandafter\expandafter\serial@trycols
    \fi
  \fi}
\newcommand\serial@flushtoc{%
  \ifx\serial@tocpending\@empty\else
    \serial@pickcols
    \wlog{serialbook: contents part in \the\serial@toccols\space columns,
      widest label \the\serial@tocwide}%
    \ifnum\serial@toccols>1
      \begin{multicols}{\the\serial@toccols}\raggedcolumns
      \serial@tocpending
      \end{multicols}%
    \else
      \serial@tocpending
    \fi
    \global\let\serial@tocpending\@empty
    \global\serial@tocwide\z@
  \fi}
\let\serial@tocpart\tocpart
\let\serial@tocchap\tocchap
\renewcommand\tocpart[3]{\serial@flushtoc\serial@tocpart{#1}{#2}{#3}}
\renewcommand\tocchap[2]{%
  \settowidth\@tempdima{\small #1}%
  \ifdim\@tempdima>\serial@tocwide \global\serial@tocwide\@tempdima\fi
  \g@addto@macro\serial@tocpending{\serial@tocchap{#1}{#2}}}
\setlength{\columnsep}{14pt}
\setlength{\multicolsep}{0pt}

% -------------------------------------------------------------------- parts
\newcommand\arc[2]{% label, title
  \cleartorecto\thispagestyle{empty}%
  \addtocontents{toc}{\protect\tocpart{#1}{#2}{\thepage}}%
  \null\vskip 12\baselineskip
  {\centering
   \ifblank{#1}{}{{\serialcaps{#1}\par}\vskip 1.4\baselineskip}
   {\LARGE\serial@display{#2}\par}
   \vskip 2\baselineskip
   \serialornament\par}
  \clearpage\thispagestyle{empty}\null\clearpage}

% ----------------------------------------------------------------- chapters
% #1 title of the part (can be empty), #2 the chapter head.
\newcommand\chap[2]{%
  \clearpage\thispagestyle{serialopen}%
  \markright{\ifblank{#1}{}{#1\enspace}#2}%
  \addtocontents{toc}{\protect\tocchap{#2}{\thepage}}%
  \noindent\vbox to 9\baselineskip{\hsize\textwidth\centering
    \vskip 3\baselineskip
    \ifblank{#1}{}{{\small\serialcaps{#1}\par}}
    \vskip 0.9\baselineskip
    {\LARGE\seriallining #2\par}
    \vss}\par\nobreak}

% ------------------------------------------------------------- text elements
\newcommand\scenebreak[1][]{%
  \par\needspace{5\baselineskip}\vskip\baselineskip
  {\centering\ifblank{#1}{\serialornament}{#1}\par}\nobreak
  \vskip\baselineskip}
\newcommand\blankline{\par\vskip\baselineskip}
\newcommand\subhead[1]{%
  \par\needspace{4\baselineskip}\vskip\baselineskip
  {\centering\small\serialcaps{#1}\par}\nobreak\vskip\baselineskip}
\newcommand*\linebreakhere{\ifhmode\unskip\fi\newline}
\newcommand*\textsmaller[1]{{\small #1}}
\newenvironment{centered}{\par\begingroup\centering}{\par\endgroup}
\newenvironment{flushedright}{\par\begingroup\raggedleft}{\par\endgroup}
\newenvironment{indented}[1]%
  {\par\begingroup\advance\leftskip #1\dimexpr 1.5em\relax\noindent\ignorespaces}%
  {\par\endgroup}
\newenvironment{indentedblock}[1]%
  {\par\begingroup\advance\leftskip #1\dimexpr 1.5em\relax}{\par\endgroup}
\newenvironment{quoteblock}%
  {\par\addvspace{\baselineskip}\begingroup
   \advance\leftskip 1.5em \advance\rightskip 1.5em}%
  {\par\endgroup\addvspace{\baselineskip}}
\newenvironment{seriallist}%
  {\begin{list}{\textbullet}{\topsep 0.5\baselineskip \itemsep\z@ \parsep\z@
     \partopsep\z@ \leftmargin 1.5em \labelwidth 1em \labelsep 0.5em}}{\end{list}}
\newcounter{serialenumi}
\newenvironment{serialenum}%
  {\begin{list}{\seriallining\arabic{serialenumi}.}{\usecounter{serialenumi}%
     \topsep 0.5\baselineskip \itemsep\z@ \parsep\z@ \partopsep\z@
     \leftmargin 1.5em \labelwidth 1em \labelsep 0.5em}}{\end{list}}
\newenvironment{preblock}%
  {\par\addvspace{0.5\baselineskip}\begingroup\small\ttfamily\raggedright
   \parindent\z@}{\par\endgroup\addvspace{0.5\baselineskip}}
\newcommand\preline[1]{\noindent #1\par}
\newenvironment{serialtable}[1]%
  {\par\addvspace{0.5\baselineskip}\noindent\small\begin{tabular}{#1}}%
  {\end{tabular}\par\addvspace{0.5\baselineskip}}

% -------------------------------------------------------------- back matter
% The colophon is on the last right page. The page after it is empty, so the
% page count is an even number.
\newcommand\backpages{%
  \cleartorecto\thispagestyle{empty}%
  \null\vfill
  {\centering\small\ColophonText\par}
  \vskip 3\baselineskip
  \clearpage\thispagestyle{empty}\null\clearpage}

\endinput
