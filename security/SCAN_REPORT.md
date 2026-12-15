# Scan report (2026-12-15)

Tools: semgrep 1.189.0 with `p/default` + `p/security-audit` + `p/python` (1,100+ rules; not committed, see `security/semgrep-rules/README.md`),
flawfinder 2.0.20 (via `security/flawfinder_any_encoding.py`, so that no file is skipped for encoding errors),
pip-audit 2.10.1 (PyPI + OSV). Run again with `security/scan.sh`.

"Critical" below means semgrep severity `ERROR` or flawfinder level 4-5 (5 is the maximum).

| Scope | semgrep | flawfinder |
|---|---|---|
| This tree (68 files, `security/scan.sh`) | **0 findings** | **0 hits** (no C/C++ in the tree) |
| Upstream 6.2 tree as published (104 files) | 0 ERROR, 4 WARNING (2x GitHub Actions tags not pinned to a SHA, 2x `urllib` in `release.py`), all in files that were removed | no C/C++ |
| Sources of the 15 locked packages (57,271 files, nothing excluded) | 215 ERROR / 959 WARNING / 14 other | level 5: **0**, level 4: **476** (2,464 hits in total, 0 files skipped) |
| Locked versions against known advisories | pip-audit: **no known vulnerabilities** (PyPI and OSV) | |

## What the 215 semgrep ERRORs in dependency sources are

| Group | Count | Verdict |
|---|---|---|
| Test and benchmark code (fontTools, lxml, glyphsLib, ttfautohint `lib/numberset-test.c`, ...) | 143 | not installed by the wheels |
| Build, docs, CI, gnulib, `setup.py` (`shell=True`, `${{ }}` in workflows) | 43 | not installed, not run: we install wheels only |
| Library code | 29 | below |

The 29 library hits:

* 14 are `python36/37-compatibility` rules (`importlib`, `math`, `Popen`): style rules for Python < 3.8, irrelevant on 3.12.
* 13 are `use-defused-xml` in fontTools (`misc/etree.py`, `xmlReader.py`, `glifLib.py`), lxml (`sax.py`) and glyphsLib (`glyphdata.py`).
  These libraries parse XML with the standard parser. The build only parses UFO files that glyphsLib has just written from
  `FiraCode.glyphs` in the same run and glyphsLib's own bundled `GlyphData.xml`. No untrusted XML reaches them. (fontTools' XXE advisory CVE-2023-45139 is fixed from 4.43; this tree pins 4.69.1.) **Accepted.**
* 3 are `double-free` in ttfautohint `lib/tagpos.c` (lines 382, 511, 626). **False positives**: the pointer is freed, re-assigned by
  `TA_read_coverage_table()` (or set to `NULL`) and only then freed again; the early `return error` happens before the re-assignment, so no path frees it twice. (Read by hand; semgrep's rule is not flow-sensitive.)
* `diff/*.py` in fontTools (`dangerous-subprocess-use`) is the `fonttools diff` command, which fontmake does not import. The 4 harfbuzz `check-*.py` / `gen-ragel-artifacts.py` are developer scripts in the sdist, not in the wheel.

## flawfinder level 4 (476)

| Package | Hits | Where | Verdict |
|---|---|---|---|
| cffsubr | 392 | Adobe AFDKO command-line tools (`spot`, `makeotf`, `sfntdiff`, ...) in `external/afdko/c/` | Only `tx` is compiled into the wheel, and only the CFF (`.otf`) path calls it. The TTF build never does. Generic `sprintf`/`strcpy` warnings. |
| ttfautohint-py | 68 | bundled FreeType 2.13.3, HarfBuzz 8.5.0 and ttfautohint 1.8.4 | `sprintf`/`vfprintf` with non-constant format and `strcpy` in macros; input is the TTF fontmake has just produced from this repo. One hit (`maingui.cpp: QLocale::system()`) is not even C `system()`, and the Qt GUI is not built (`--without-qt` in ttfautohint-py's Makefile). |
| compreffor | 10 | `mingw-std-threads` (Windows only) | not built on macOS |
| lxml, unicodedata2 | 3 + 3 | generated `etree.c`; `strcpy` of fixed Hangul syllable tables | bounded |

**No hit is exploitable in this pipeline, because every parser runs on files produced inside the same build.** A reviewer who wants more should
look at ttfautohint's `frontend/main.cpp` and `lib/sds.c`.

## Not covered by these scans

* The wheels are compiled binaries; the scans read the matching **sdist** sources. Wheel contents are pinned by sha256 (`deps/wheels-macos-arm64-cp312.sha256`), but nothing here proves that a wheel was built from that sdist.
* The ttfautohint wheel embeds FreeType 2.13.3 and HarfBuzz 8.5.0, and the lxml wheel embeds libxml2/libxslt. pip-audit does not see those. Ask your SCA tool to look inside the wheels if policy requires it.
* The Python interpreter and macOS system libraries.
* `FiraCode.glyphs` (1.9 MB text source) is scanned only with semgrep's generic rules; it is font data, not code.
