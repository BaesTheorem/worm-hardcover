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
\providecommand*\serialtoccolumns{1}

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

% ------------------------------------------------------------------ contents
% The list names each part on one line and each chapter on one line below it.
% \serialtoccolumns is 1 (one chapter on each line, the default) or the
% number of columns for the chapters of a part.
%
% One column: the list has a measure of its own in the middle of the text
% block, so that a short label is not far from its page number. The measure
% is the widest line of the list (label, space, page number). It is not less
% than \serialtocmin of the text width and not more than the text width.
% A list that is too long for its first page breaks between two parts. The
% class takes the break that makes the two pages most equal. When no break
% between two parts fits, the pages fill in sequence.
\providecommand*\serialtocmin{0.62}
\newdimen\serial@tocinset      % space on each side of the list
\newdimen\serial@tocwide       % widest chapter label of the open unit
\newdimen\serial@tocwidest     % widest chapter label of the list
\newdimen\serial@tocheadwide   % widest part line without its page number
\newdimen\serial@tocsink       % space above the head of the list
\newdimen\serial@tocA
\newdimen\serial@tocB
\newdimen\serial@tocbest
\newcount\serial@toccols
\newcount\serial@tocn          % units of the list: a part with its chapters
\newcount\serial@tocunitn      % chapters of the open unit
\newcount\serial@tocleft       % chapters of a unit that are not set yet
\newcount\serial@tocbreak      % the unit that starts the second page, or 0
\newcount\serial@toci
\newcount\serial@tocj
\newcount\serial@tock
\newcommand\serial@tocunit{}
\newcommand\serial@tocunithead{}

% In one column a page of the list breaks at a penalty only. The glue of
% \needspace gives a break a low cost when the page is not full, and TeX
% then stops a page at its last part line and does not fill it. The columns
% keep \needspace, because a column block cannot hold its part line.
\newcommand\serial@tocneed{}
\newcommand\serial@tocpart[3]{% label, title, page
  \par\addvspace{0.9\baselineskip}\serial@tocneed
  {\leftskip\serial@tocinset\rightskip\serial@tocinset
   \noindent\strut
   \ifblank{#1}{}{{\small\serialcaps{#1}}\ifblank{#2}{}{\enspace\textperiodcentered\enspace}}%
   {\itshape #2}\hfill{\seriallining #3}\par}%
  \nobreak\vskip 0.25\baselineskip}
% One chapter of the contents. A label that is too long for its line goes to
% a second line with an indent. The lines are not justified, a label has no
% hyphens, and the lines of one entry stay together. The first two chapters of
% a part stay with its part line, and the last two chapters stay together.
\newcommand\serial@tocchap[2]{% title, page
  {\small\leftskip\dimexpr\serial@tocinset+1em\relax
   \rightskip\dimexpr\serial@tocinset+2.2em\relax plus 1fil\relax
   \parfillskip -2.2em plus -1fil\relax
   \hyphenpenalty\@M\exhyphenpenalty\@M\interlinepenalty\@M
   \noindent\hskip-1em\strut\ignorespaces #1\nobreak\hfill
   \hbox to 2.2em{\hfil\seriallining #2}\par}%
  \global\advance\serial@tocleft\m@ne
  \ifnum\serial@tocleft=\@ne \nobreak
  \else\ifnum\serial@tocleft=\numexpr\serial@tocunitn-1\relax \nobreak\fi\fi}

% The contents file calls \tocpart and \tocchap. They do not set type: they
% collect the list as units, and \serial@contents sets the units.
\newcommand\tocpart[3]{%
  \serial@closeunit
  \settowidth\@tempdima{{\small\serialcaps{#1}}\enspace\textperiodcentered
    \enspace{\itshape #2}}%
  \ifdim\@tempdima>\serial@tocheadwide \global\serial@tocheadwide\@tempdima\fi
  \gdef\serial@tocunithead{\serial@tocpart{#1}{#2}{#3}}}
\newcommand\tocchap[2]{%
  \settowidth\@tempdima{\small #1}%
  \ifdim\@tempdima>\serial@tocwide \global\serial@tocwide\@tempdima\fi
  \global\advance\serial@tocunitn\@ne
  \g@addto@macro\serial@tocunit{\serial@tocchap{#1}{#2}}}
\newcommand\serial@closeunit{%
  \@tempswafalse
  \ifx\serial@tocunit\@empty\else\@tempswatrue\fi
  \ifx\serial@tocunithead\@empty\else\@tempswatrue\fi
  \if@tempswa
    \global\advance\serial@tocn\@ne
    \global\expandafter\let\csname serial@unit@\the\serial@tocn\endcsname\serial@tocunit
    \global\expandafter\let\csname serial@unithead@\the\serial@tocn\endcsname
      \serial@tocunithead
    \expandafter\xdef\csname serial@unitn@\the\serial@tocn\endcsname{\the\serial@tocunitn}%
    \expandafter\xdef\csname serial@unitw@\the\serial@tocn\endcsname{\the\serial@tocwide}%
    \ifdim\serial@tocwide>\serial@tocwidest \global\serial@tocwidest\serial@tocwide\fi
    \global\let\serial@tocunit\@empty
    \global\let\serial@tocunithead\@empty
    \global\serial@tocunitn\z@
    \global\serial@tocwide\z@
  \fi}

\newcommand\serial@tochead{% the space above is \serial@tocsink
  \null\vskip\serial@tocsink
  {\centering\small\serialcaps{Contents}\par}
  \vskip 1.6\baselineskip}
\newcommand\serial@contents{%
  % The file is read here without \@starttoc, which reads it in a group of
  % its own.
  \begingroup\parindent\z@\raggedbottom\makeatletter
  \@input{\jobname.toc}\serial@closeunit
  \ifnum\serialtoccolumns>\@ne \serial@contentscolumns \else \serial@contentsone \fi
  \if@filesw
    \newwrite\tf@toc
    \immediate\openout\tf@toc\jobname.toc\relax
  \fi
  \endgroup}

% ---- one column
% The distance from the first baseline of a unit to its last baseline. Each
% line of the list has a strut, thus the box that holds the unit is that
% distance, the height of a strut and the space of 0.9 lines above a unit.
\newcommand\serial@measureunit[1]{%
  \setbox\z@\vbox{\hsize\textwidth
    \hrule\@height\z@\nobreak\vskip 0.9\baselineskip
    \csname serial@unithead@#1\endcsname\csname serial@unit@#1\endcsname}%
  \expandafter\xdef\csname serial@unitd@#1\endcsname{%
    \the\dimexpr\ht\z@-0.9\baselineskip-\ht\strutbox\relax}}
% \dimen@ becomes the distance from the first baseline to the last baseline
% of the units #1 to #2. Two units are 1.9 lines apart.
\newcommand\serial@span[2]{%
  \dimen@\z@ \serial@tocj=#1\relax
  \@whilenum\serial@tocj<\numexpr#2+1\relax\do{%
    \advance\dimen@\csname serial@unitd@\the\serial@tocj\endcsname\relax
    \ifnum\serial@tocj>#1\relax \advance\dimen@ 1.9\baselineskip \fi
    \advance\serial@tocj\@ne}}
% Room on a page, as the distance from the first baseline of the list to its
% last baseline. The last baseline of a page is (lines - 1) lines below the
% first one. The depth of the last line (0.3 line) counts, because glue
% follows it, and 0.1 line stays free. On the first page the head takes 3.6
% lines and the space above it: 4 lines, or as little as 2 lines when that
% lets the list fit.
\newcommand\serial@roomnext{\dimexpr\serial@lines\baselineskip-1.4\baselineskip\relax}
\newcommand\serial@roomfirst{\dimexpr\serial@lines\baselineskip-7.0\baselineskip\relax}
\newcommand\serial@sinkfor[1]{% the space above the head for a first page of #1
  \serial@tocsink=\dimexpr\serial@lines\baselineskip-5.0\baselineskip-#1\relax
  \ifdim\serial@tocsink>4\baselineskip \serial@tocsink=4\baselineskip \fi}
\newcommand\serial@plan{%
  \serial@tocbreak\z@ \serial@tocsink=4\baselineskip
  \ifnum\serial@tocn>\z@
    \serial@span{1}{\the\serial@tocn}\serial@tocA\dimen@
    \ifdim\serial@tocA>\serial@roomfirst
      \serial@tocbest\maxdimen
      \serial@tock\@ne
      \@whilenum\serial@tock<\serial@tocn\do{%
        \serial@span{1}{\the\serial@tock}\serial@tocA\dimen@
        \serial@span{\numexpr\serial@tock+1\relax}{\the\serial@tocn}\serial@tocB\dimen@
        \ifdim\serial@tocA>\serial@roomfirst\else
          \ifdim\serial@tocB>\serial@roomnext\else
            \dimen@=\dimexpr\serial@tocA-\serial@tocB\relax
            \ifdim\dimen@<\z@ \dimen@-\dimen@ \fi
            \ifdim\dimen@>\serial@tocbest\else
              \serial@tocbest\dimen@
              \serial@tocbreak=\numexpr\serial@tock+1\relax
              \serial@sinkfor{\serial@tocA}%
            \fi
          \fi
        \fi
        \advance\serial@tock\@ne}%
      \ifnum\serial@tocbreak=\z@ \serial@tocsink=2\baselineskip \fi
    \else
      \serial@sinkfor{\serial@tocA}%
    \fi
  \fi}
\newcommand\serial@contentsone{%
  \begingroup\small
    \@tempdima=\dimexpr\serial@tocwidest+3.7em\relax
    \@tempdimb=\dimexpr\serial@tocheadwide+3.7em\relax
    \ifdim\@tempdimb>\@tempdima \@tempdima\@tempdimb \fi
    \@tempdimb=\serialtocmin\textwidth
    \ifdim\@tempdimb>\@tempdima \@tempdima\@tempdimb \fi
    \ifdim\@tempdima>\textwidth \@tempdima\textwidth \fi
    \global\serial@tocinset=\dimexpr(\textwidth-\@tempdima)/2\relax
  \endgroup
  \serial@toci\z@
  \@whilenum\serial@toci<\serial@tocn\do{%
    \advance\serial@toci\@ne
    \serial@measureunit{\the\serial@toci}}%
  \serial@plan
  \wlog{serialbook: contents in one column, measure
    \the\dimexpr\textwidth-2\serial@tocinset\relax, \the\serial@tocn\space units,
    second page from unit \the\serial@tocbreak, space above the head \the\serial@tocsink}%
  \serial@tochead
  \serial@toci\z@
  \@whilenum\serial@toci<\serial@tocn\do{%
    \advance\serial@toci\@ne
    \ifnum\serial@toci=\serial@tocbreak \clearpage \fi
    \global\serial@tocunitn=\csname serial@unitn@\the\serial@toci\endcsname\relax
    \global\serial@tocleft\serial@tocunitn
    \csname serial@unithead@\the\serial@toci\endcsname
    \csname serial@unit@\the\serial@toci\endcsname}}

% ---- columns
% The chapters of a part run in \serialtoccolumns columns, or in a smaller
% number of columns (not less than two) when the widest label of the part
% does not fit on one line of a column.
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
\newcommand\serial@contentscolumns{%
  \global\serial@tocinset\z@ \serial@tocsink=4\baselineskip
  \def\serial@tocneed{\needspace{3.5\baselineskip}}%
  \global\serial@tocunitn\z@ \global\serial@tocleft=100000
  \serial@tochead
  \serial@toci\z@
  \@whilenum\serial@toci<\serial@tocn\do{%
    \advance\serial@toci\@ne
    \csname serial@unithead@\the\serial@toci\endcsname
    \serial@tocwide=\csname serial@unitw@\the\serial@toci\endcsname\relax
    \serial@pickcols
    \wlog{serialbook: contents part in \the\serial@toccols\space columns,
      widest label \the\serial@tocwide}%
    \ifnum\serial@toccols>\@ne
      \begin{multicols}{\the\serial@toccols}\raggedcolumns
      \csname serial@unit@\the\serial@toci\endcsname
      \end{multicols}%
    \else
      \csname serial@unit@\the\serial@toci\endcsname
    \fi}}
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
