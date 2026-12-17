#! /usr/bin/env python3
"""Remove or fix the few pieces of third-party code in ./venv that a semgrep ERROR-level scan flags.

Run by bootstrap_macos.sh right after the hash-checked install. Each step either deletes a file the
font build never imports, or replaces a stdlib XML parser by the parser that is already installed and
already hardened (lxml with resolve_entities=False), or forbids XML entity declarations (what
defusedxml does). The edits are bound to the exact versions in requirements.lock: if a version
changes, this script stops instead of patching blind. Idempotent. Stdlib only.

Run with the venv's interpreter:  venv/bin/python script/harden_venv.py
"""
import glob, importlib.metadata as md, os, sys, sysconfig

EXPECTED = {"fonttools": "4.69.1", "glyphslib": "6.17.2", "lxml": "6.2.1"}

NO_ENTITIES = '''        def _forbid_entity_declaration(*_args):
            raise ValueError("XML entity declarations are not allowed")

        parser = ParserCreate()
        parser.EntityDeclHandler = _forbid_entity_declaration
'''
EXPAT_OLD = "        from xml.parsers.expat import ParserCreate\n\n        parser = ParserCreate()\n"
EXPAT_NEW = "        from pyexpat import ParserCreate\n\n" + NO_ENTITIES

LXML_REQUIRED_TAIL = '''except ImportError as e:  # the xml.etree fallback was removed: lxml is a pinned dependency
    raise ImportError("fontTools.misc.etree needs lxml") from e
'''

site = sysconfig.get_paths()["purelib"]
changed = []

def check_versions():
  for name, want in EXPECTED.items():
    have = md.version(name)
    if have != want:
      sys.exit(f"harden_venv: {name} is {have}, this script was written for {want}; re-review the edits")

def p(rel):
  return os.path.join(site, *rel.split("/"))

def delete(rel):
  import shutil
  for path in glob.glob(p(rel)):
    shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
    changed.append("deleted " + rel)
  for cache in glob.glob(os.path.join(os.path.dirname(p(rel)), "__pycache__", os.path.basename(rel).split("*")[0].replace(".py", "") + "*")):
    os.remove(cache)

def edit(rel, old, new, done_marker):
  path = p(rel)
  text = open(path, encoding="utf-8").read()
  if done_marker in text:
    return
  if text.count(old) != 1:
    sys.exit(f"harden_venv: {rel}: expected text not found exactly once")
  open(path, "w", encoding="utf-8", newline="").write(text.replace(old, new))
  changed.append("patched " + rel)

def main():
  check_versions()

  # never imported by fontmake / ufo2ft / glyphsLib / ttfautohint
  delete("fontTools/diff")            # `fonttools diff` command (subprocess use)
  delete("fontTools/misc/testTools.py")  # unit-test helpers
  delete("lxml/sax.py")               # lxml's SAX bridge
  delete("lxml/sax.*.so")

  # fontTools: lxml is installed, so drop the unhardened xml.etree fallback.
  path = p("fontTools/misc/etree.py")
  text = open(path, encoding="utf-8").read()
  marker = "except ImportError:\n    try:\n        from xml.etree.cElementTree import *"
  if LXML_REQUIRED_TAIL not in text:
    if text.count(marker) != 1:
      sys.exit("harden_venv: fontTools/misc/etree.py: fallback block not found exactly once")
    open(path, "w", encoding="utf-8", newline="").write(text[: text.index(marker)] + LXML_REQUIRED_TAIL)
    changed.append("patched fontTools/misc/etree.py")

  # type alias only; the xml.etree import is not needed at runtime
  edit("fontTools/annotations.py",
       "from xml.etree.ElementTree import Element as ElementTreeElement\n", "",
       'ElementType = Union["LxmlElement"]')
  edit("fontTools/annotations.py",
       'ElementType = Union[ElementTreeElement, "LxmlElement"]', 'ElementType = Union["LxmlElement"]',
       'ElementType = Union["LxmlElement"]')

  # expat parsers (TTX reader, GLIF reader): refuse entity declarations
  edit("fontTools/misc/xmlReader.py", EXPAT_OLD, EXPAT_NEW, "_forbid_entity_declaration")
  edit("fontTools/ufoLib/glifLib.py", EXPAT_OLD, EXPAT_NEW, "_forbid_entity_declaration")

  # glyphsLib reads its own bundled GlyphData.xml: use lxml, no entities, no network
  edit("glyphsLib/glyphdata.py", "import xml.etree.ElementTree\n", "from lxml import etree as _lxml_etree\n",
       "_lxml_etree")
  edit("glyphsLib/glyphdata.py",
       "glyph_data = xml.etree.ElementTree.parse(glyphdata_file).getroot()",
       "glyph_data = _lxml_etree.parse(\n"
       "                glyphdata_file,\n"
       "                _lxml_etree.XMLParser(resolve_entities=False, no_network=True, remove_comments=True, remove_pis=True),\n"
       "            ).getroot()",
       "_lxml_etree.parse(")

  # The only ERROR-level hits left are semgrep's python36/37-compatibility lint: it flags stdlib APIs
  # that did not exist in Python 3.6 (importlib.resources, math.remainder, math.tau). bootstrap_macos.sh
  # enforces Python 3.12, so these cannot be fixed or deleted; they are suppressed inline, per line.
  waiver = "  # nosemgrep: {}  (python 3.12 only, see security/SCAN_REPORT.md)"
  imp, mat = "python37-compatibility-importlib2", "python37-compatibility-math1"
  for rel, line, rule in [
      ("cffsubr/__init__.py", "    from importlib.resources import as_file, files", imp),
      ("cffsubr/__init__.py", "    from importlib.resources import path", imp),
      ("glyphsLib/glyphdata.py", "            from importlib.resources import files", imp),
      ("ttfautohint/__init__.py", "from importlib.resources import as_file, files, is_resource", imp),
      ("glyphsLib/filters/cornerComponents.py",
       "    return math.remainder(angle_of(direction) - angle_of(vector), math.tau)", mat),
      ("glyphsLib/filters/cornerComponents.py",
       "                + math.remainder(out_angle - in_angle, math.tau) / 2", mat),
      ("glyphsLib/filters/cornerComponents.py",
       "            return turns[0] + math.remainder(turns[1] - turns[0], math.tau) / 2", mat),
  ]:
    edit(rel, line + "\n", line + waiver.format(rule) + "\n", line + "  # nosemgrep")

  print("harden_venv:", "; ".join(changed) if changed else "nothing to do (already hardened)")

if __name__ == "__main__":
  main()
