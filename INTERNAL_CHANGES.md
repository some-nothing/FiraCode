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

The official release was built in Dec 2021 with fontmake 2.4 / gftools 0.7.4. This build uses fontmake 3.12 / ufo2ft 3.11 / fontTools 4.69.
The binaries are therefore expected to differ in table layout, subroutinisation and hinting bytes. The official 6.2 binaries were not available
when this tree was prepared, so no glyph-by-glyph comparison was done. What `script/verify_fonts.py` checks: version string `Version 6.002`,
at least 2000 glyphs (this build: 2030), a `calt` feature, `post.isFixedPitch`, and ttfautohint instructions. Compare visually before rolling out.
