# Build dependencies

Only what `script/build.sh` really uses. All of it is installed with `pip --require-hashes --only-binary=:all:`,
so pip refuses any file whose sha256 is not in `requirements.lock` and never runs a build backend.

Nothing else is needed: no brew formula, no npm, no Maven/Clojure, no Docker, no git submodule, no `git+https://` URL.
(`ttfautohint` comes inside the `ttfautohint-py` wheel, so `brew install ttfautohint` is no longer needed.)

Python 3.12 itself is the one thing this tree does not install. Use the company-approved build (python.org installer,
`brew install python@3.12`, or the pipeline image).

## Packages (macOS arm64, CPython 3.12)

| Package | Version | Why | License | Wheel size |
|---|---|---|---|---|
| attrs | 26.1.0 | ufoLib2 dependency | MIT | 0.07 MB |
| booleanOperations | 0.10.0 | overlap removal | MIT | 0.02 MB |
| cffsubr | 0.4.0 | CFF subroutinizer (imported by ufo2ft, unused for TTF) | Apache 2.0 | 0.73 MB |
| compreffor | 0.6.0 | CFF subroutinizer (same) | Apache 2.0 | 0.13 MB |
| fontmake | 3.12.2 | direct: .glyphs -> TTF driver | Apache Software License 2.0 | 0.04 MB |
| fontMath | 0.11.0 | master interpolation | MIT | 0.03 MB |
| fonttools | 4.69.1 | font tables, feature compiler | MIT | 3.76 MB |
| glyphsLib | 6.17.2 | reads .glyphs | Apache Software License 2.0 | 0.95 MB |
| lxml | 6.2.1 | XML (UFO plist/glif) - bundles libxml2 | BSD-3-Clause | 8.81 MB |
| openstep_plist | 0.5.2 | .glyphs parser (C) | MIT | 0.28 MB |
| pyclipper | 1.4.0 | booleanOperations backend (C++) | MIT | 0.27 MB |
| ttfautohint-py | 0.6.1 | direct: bundles the ttfautohint binary (1.8.4.16) | MIT | 2.00 MB |
| ufo2ft | 3.11.0 | compiles UFO to TTF | MIT | 0.17 MB |
| ufoLib2 | 0.19.1 | UFO I/O | Apache-2.0 | 0.06 MB |
| unicodedata2 | 18.0.0 | newer Unicode data for fonttools | Apache-2.0 | 0.51 MB |

`wheels-macos-arm64-cp312.sha256` lists the exact 15 files pip fetches on the target (sha256 each).

## Vulnerability check (2026-12-15)

`pip-audit -r requirements.lock --require-hashes` against both PyPI advisories and OSV: **No known vulnerabilities found**
for all 15 pins. Re-run it right before you ask for approval; advisories change daily.

The versions are the latest at resolution time. If the proxy rejects one, the newest *older* version that still builds
should be tried with `script/build.sh`; `script/verify_fonts.py` fails the build if the output is not a valid 6.2.

## Why this is much smaller than upstream's list

Upstream 6.2's bootstrap installs `gftools` from `git+https://github.com/googlefonts/gftools` (unpinned branch head),
`fontbakery`, `Pillow==5.4.1`, `requests==2.21.0`, `urllib3==1.24.1`, `pycairo` and unpinned `fontmake`, plus brew
`ttfautohint woff2 sfnt2woff-zopfli` from a third-party tap. gftools only supplied `fix-dsig` (obsolete table),
`fix-vf-meta/fix-nonhinting/fix-gasp` (variable font only) and QA. Dropping those removes ~80 transitive packages
(Pillow, requests, urllib3, protobuf, pygit2, cryptography, PyGithub, ...).
The four versions upstream pinned by hand alone (Pillow 5.4.1, requests 2.21.0, urllib3 1.24.1, idna 2.8) have 169 published advisories
(pip-audit, 2026-12-15), so the upstream list could never pass a CVE gate.
