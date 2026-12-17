# Changes against upstream Fira Code 6.2

Base: tag `6.2`, commit `eee6db993696aba61ff4eef03698e2987d79910c` (see `BASELINE.txt`).
Target: Apple Silicon macOS, static TTF, no network access during the build.

## Font source

| File | Change | Why |
|---|---|---|
| `FiraCode.glyphs` | In 16 features (`cv01 cv02 cv15 cv16 cv19..cv29 cv32`) the `notes` lost the `Name: ` prefix. 16 lines, nothing else. | Without it current fontTools refuses to compile: `featureNames` is only legal in `ss01..ss20`, and glyphsLib turns `Name:` notes into `featureNames`. Upstream made the same fix in `d80b0f0` ("Fixed building on the latest fontmake", 2022-03-15). Side effect: those 16 features have no UI label in the font's `name` table. Glyph shapes and substitutions are untouched. |

## Build

| Upstream 6.2 | Here | Why |
|---|---|---|
| `bootstrap_macos.sh`: `easy_install`, Pillow 5.4.1, requests 2.21.0, urllib3 1.24.1, `pip install git+https://github.com/googlefonts/gftools`, unpinned fontmake and fontbakery, brew taps | `bootstrap_macos.sh`: venv + `requirements.lock` (15 packages, sha256-pinned, wheels only) | reproducible, no git URL, passes a CVE gate |
| `brew install ttfautohint woff2 sfnt2woff-zopfli` (+ third-party tap) | `ttfautohint-py` wheel (contains ttfautohint 1.8.4.16) | brew and the tap are no longer needed |
| `/usr/local/opt/libffi` (Intel brew prefix) | refuses to run unless `uname -m` is `arm64` | no Intel macOS |
| `gftools fix-dsig` after each weight | removed | DSIG is obsolete; upstream dropped the step later too |
| `build.sh`: ttf + variable + woff2 + woff | `build.sh`: ttf, then `verify_fonts.py` | web fonts and the variable font are not wanted, and they were the only reason for gftools and the brew tools |
| `package.sh`: `git describe --tags` | version from `VERSION` | the pipeline strips tags and history |
| `common.py`: version from `GITHUB_REF` | `--version`, `FIRACODE_VERSION`, then `VERSION` | same |

## Hardening of installed third-party code

`script/harden_venv.py` (run by `bootstrap_macos.sh`) deletes four unused modules, replaces stdlib XML parsers by hardened ones in fontTools/glyphsLib,
and adds 7 inline `# nosemgrep` markers, so that a semgrep ERROR scan of `./venv` is clean. It stops if a locked version changes.
The venv is created without pip. Details: `security/SCAN_REPORT.md`.

## Removed

| Path | What it was |
|---|---|
| `.github/` (CI, FUNDING) | GitHub Actions build and release |
| `script/release.py` | uploads a zip to GitHub Releases with a token; stubs for npm / Homebrew / Scoop / Google Fonts publishing |
| `Dockerfile`, `Makefile`, `script/build_docker.sh`, `script/bootstrap_linux.sh` | Linux/Docker build |
| `package.json` | npm metadata for publishing; no npm dependencies existed |
| `clojure/`, `deps.edn`, `script/{nrepl.sh,check,check_widths,progress.clj,update_glyphs.sh,everything}` | Clojure generator that rewrites `FiraCode.glyphs` from `features/`; pulls from Maven/Clojars |
| `script/build_variable.sh`, `build_woff.sh`, `build_woff2.sh`, `distr/fira_code.css`, `distr/specimen.html` | variable font and web fonts |
| `googlefonts-qa/` | Google Fonts QA notes, unpinned requirements, ~60 screenshots |
| `extras/*.png`, `*.gif` | README screenshots (the only binary files in the repo). `README.md` still links to them, so its images no longer render. |

`features/` and `classes/` are kept but inert: only the removed Clojure generator read them. `FiraCode.glyphs` is the single source of truth for the build.

## Added

`VERSION`, `BASELINE.txt`, `requirements.in`, `requirements.lock`, `deps/`, `script/verify_fonts.py`, `security/` (offline semgrep/flawfinder scan), this file, `BUILD_MACOS.md`.

## Not byte-identical to the official 6.2 release

The official release was built in Dec 2021 with fontmake 2.4 / gftools 0.7.4. This build uses fontmake 3.12 / ufo2ft 3.11 / glyphsLib 6.17 / fontTools 4.69.

Compared on 2026-12-15 against the 6 TTFs in the npm package `firacode@6.2.0` (upstream's `distr/`; the GitHub release zip was not fetched, and the npm package is assumed to carry the same files).
Same in all 6 weights: glyph count (2030), unitsPerEm (1950), version string `Version 6.002`, `isFixedPitch`, ascender/descender, weight class, the full set of GSUB and GPOS feature tags, and the code points covered (1586).
Differences:

| What | Official | This build | Impact |
|---|---|---|---|
| Outlines | | cubic-to-quadratic conversion differs | per-glyph area differs by at most 0.17 % (largest in Medium); 12-33 glyphs per weight differ by more than 1 unit² |
| Glyph names | 77 use long names (`strokeshortoverlay`, `Yotgreek`, ...) | same glyphs are `uni0335`, `uni037F`, ... | cosmetic; the code points map to the same shapes (`--no-production-names` makes it worse: ~1,070 names differ) |
| Advance width of U+0335, U+0336, `uni0326.case` | 1200 | 0 | glyphsLib now zeroes the width of Nonspacing marks (as Glyphs.app does). These are combining stroke/comma overlays; every other glyph has the same advance |
| `DSIG` table | dummy DSIG | absent | none (obsolete table; `gftools fix-dsig` removed) |
| Hinting bytes, table layout | | | not compared |

Compare visually before rolling out. `script/verify_fonts.py` checks: version string, at least 2000 glyphs (this build: 2030), a `calt` feature, `post.isFixedPitch`, and ttfautohint instructions.
