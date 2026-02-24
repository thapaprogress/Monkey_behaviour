% --------------------------------------------------------------------------
% J-NaNA.cls — Journal of Networking and Network Applications Class
% Compatible with IEEE-style papers
% --------------------------------------------------------------------------
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{J-NaNA}[2025/10/27 Journal of Networking and Network Applications]

% Load base IEEEtran as foundation
\LoadClass[10pt,journal,twocolumn]{IEEEtran}

% ------------------------------------------------------------
% Additional customizations
% ------------------------------------------------------------
\RequirePackage{geometry}
\geometry{margin=0.75in}

\RequirePackage{setspace}
\setstretch{1.05}

\RequirePackage{titlesec}
\titleformat{\section}{\bfseries\large}{\thesection.}{1em}{}
\titleformat{\subsection}{\bfseries}{\thesubsection}{1em}{}

\RequirePackage{caption}
\captionsetup{font=small,labelfont=bf}

\RequirePackage{fancyhdr}
\fancyhf{}
\fancyhead[C]{\textit{Journal of Networking and Network Applications (J-NaNA)}}
\fancyfoot[C]{\thepage}
\pagestyle{fancy}

% Define abstract styling
\renewenvironment{abstract}{
  \noindent\textbf{Abstract—}
}{\par\vspace{1em}}

% Keywords style
\def\IEEEkeywordsname{Keywords}
\def\IEEEkeywords#1{\par\noindent\textbf{\IEEEkeywordsname—} #1\par\vspace{1em}}

% Bibliography
\renewcommand{\refname}{References}

% End of class
% --------------------------------------------------------------------------
