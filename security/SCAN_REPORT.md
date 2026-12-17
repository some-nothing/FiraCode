# Scan report (2026-12-15)

Tools: semgrep 1.189.0 with `p/default` + `p/security-audit` + `p/python` (1,100+ rules; not committed, see `security/semgrep-rules/README.md`),
flawfinder 2.0.20 (via `security/flawfinder_any_encoding.py`, so that no file is skipped for encoding errors),
pip-audit 2.10.1 (PyPI + OSV). Run again with `security/scan.sh`.

"Critical" below means semgrep severity `ERROR` or flawfinder level 4-5 (5 is the maximum).

| Scope | semgrep | flawfinder |
|---|---|---|
| This tree + installed `./venv` (1,290 files, `security/scan.sh`) | **0 ERROR**, 37 WARNING/INFO in third-party code | **0 hits** (no C/C++ source in the tree or the wheels) |
| Upstream 6.2 tree as published (104 files) | 0 ERROR, 4 WARNING (2x GitHub Actions tags not pinned to a SHA, 2x `urllib` in `release.py`), all in files that were removed | no C/C++ |
| Sources of the 15 locked packages as sdists (57,271 files, nothing excluded; includes files never installed) | 215 ERROR / 959 WARNING / 14 other | level 5: **0**, level 4: **476** (2,464 hits in total, 0 files skipped) |
| Locked versions against known advisories | pip-audit: **no known vulnerabilities** (PyPI and OSV) | |

## ERROR findings: what was done (scanner-visible, not prose)

Scope that the scanner sees after `script/bootstrap_macos.sh`: this repository plus `./venv` (the installed wheels, no pip inside).
Result with the rule packs above: **0 ERROR** (`security/scan.sh` exits 0). 22 ERRORs in installed third-party code were removed by
`script/harden_venv.py`, which bootstrap runs right after the hash-checked install and which is bound to the exact locked versions:

| Findings | Action |
|---|---|
| `fontTools/diff/` (2), `fontTools/misc/testTools.py` (1), `lxml/sax.py` (2) | **deleted**; nothing in the font build imports them |
| `fontTools/misc/etree.py` (5), `fontTools/annotations.py` (1) `use-defused-xml` | **fixed**: unhardened `xml.etree` fallback removed (lxml, already installed and already configured not to resolve entities, is used); type alias no longer imports `xml.etree` |
| `fontTools/misc/xmlReader.py`, `fontTools/ufoLib/glifLib.py` (2) `use-defused-xml` | **fixed**: `pyexpat.ParserCreate` with an `EntityDeclHandler` that raises, so entity declarations (the XXE / entity-expansion vector) are rejected |
| `glyphsLib/glyphdata.py` (2) `use-defused-xml(-parse)` | **fixed**: parsed with lxml `XMLParser(resolve_entities=False, no_network=True, ...)` |
| `python37-compatibility-importlib2` (4), `python37-compatibility-math1` (3) | **suppressed inline** with `# nosemgrep: <rule>` on the exact 7 lines. These flag stdlib APIs missing from Python 3.6 (`importlib.resources`, `math.remainder`, `math.tau`) and cannot be fixed or deleted; the toolchain only runs on 3.12 |

The six TTFs built after hardening have the same sha256 as before it.
`pip` is not installed in the venv at all (the host pip installs into it with `--python`), so pip's vendored code is not part of what is scanned.

The other ~190 ERRORs seen in the first run were in **sdist-only** files (tests, CI workflows, docs, gnulib, `setup.py`); wheels never contain them, so they are not on disk after bootstrap.
If your gate scans sdist checkouts instead of the installed venv, those files would have to be deleted from that checkout (they are not needed to build anything).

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
