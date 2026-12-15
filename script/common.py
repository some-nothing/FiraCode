#! /usr/bin/env python3
import argparse, os

root = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))

def version():
  """Version comes from --version, then FIRACODE_VERSION, then the VERSION file.

  It never comes from git: the internal pipeline strips tags and history."""
  parser = argparse.ArgumentParser()
  parser.add_argument('--version')
  (args, _) = parser.parse_known_args()
  if args.version:
    return args.version

  if os.getenv('FIRACODE_VERSION'):
    return os.environ['FIRACODE_VERSION']

  with open(os.path.join(root, 'VERSION')) as f:
    return f.read().strip()
