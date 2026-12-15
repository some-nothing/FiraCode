#! /usr/bin/env python3
"""Runs flawfinder but reads source files as ISO-8859-1, which accepts every byte.

Plain flawfinder silently skips (prints a warning and moves on) every file that
is not valid in the locale encoding; vendored C code such as freetype and
gnulib has many. A skipped file is an unscanned file, so we avoid that."""
import builtins, runpy, sys

_open = builtins.open

def _open_latin1(file, mode="r", *args, **kwargs):
  if "b" not in mode and "encoding" not in kwargs and len(args) < 2:
    kwargs["encoding"] = "latin-1"
  return _open(file, mode, *args, **kwargs)

builtins.open = _open_latin1
sys.argv[0] = "flawfinder"
runpy.run_module("flawfinder", run_name="__main__")
