#! /usr/bin/env python3
"""Sanity-check the built TTFs against VERSION, and print their sha256.

Needed because the internal pipeline has no git tags: nothing else ties the
output to the intended release. Exits non-zero on any problem."""
import hashlib, os, sys
import common
from fontTools.ttLib import TTFont

EXPECTED = ["Light", "Regular", "Retina", "Medium", "SemiBold", "Bold"]
MIN_GLYPHS = 2000  # 6.2 has 2030

def main(directory):
  major, minor = (int(x) for x in common.version().split("."))
  expected_name = f"Version {major}.{minor:03d}"
  errors = []
  files = sorted(f for f in os.listdir(directory) if f.endswith(".ttf"))
  if not files:
    errors.append(f"no .ttf in {directory}")
  for name in files:
    path = os.path.join(directory, name)
    font = TTFont(path)
    problems = []
    if not font["name"].getDebugName(5).startswith(expected_name):
      problems.append(f"version string {font['name'].getDebugName(5)!r}, expected {expected_name!r}")
    if len(font.getGlyphOrder()) < MIN_GLYPHS:
      problems.append(f"only {len(font.getGlyphOrder())} glyphs")
    if "calt" not in {r.FeatureTag for r in font["GSUB"].table.FeatureList.FeatureRecord}:
      problems.append("no calt feature (ligatures missing)")
    if not font["post"].isFixedPitch:
      problems.append("post.isFixedPitch is 0 (not monospaced)")
    if "fpgm" not in font or "prep" not in font:
      problems.append("no ttfautohint instructions (fpgm/prep missing)")
    with open(path, "rb") as f:
      digest = hashlib.sha256(f.read()).hexdigest()
    status = "FAIL" if problems else "ok"
    print(f"{status:4} {name}  {len(font.getGlyphOrder())} glyphs  {font['name'].getDebugName(5)}  sha256={digest}")
    errors += [f"{name}: {p}" for p in problems]
  missing = [w for w in EXPECTED if f"FiraCode-{w}.ttf" not in files]
  if missing and len(files) == len(EXPECTED):
    errors.append(f"missing weights: {missing}")
  if errors:
    print("\n".join("error: " + e for e in errors), file=sys.stderr)
    return 1
  return 0

if __name__ == "__main__":
  sys.exit(main(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(common.root, "distr", "ttf")))
