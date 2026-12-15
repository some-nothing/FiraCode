#! /usr/bin/env python3
"""Download the *source* distribution of every package in requirements.lock into
security/dep-sources/<name>-<version>/ so semgrep and flawfinder can scan the
code that ends up inside the wheels (the wheels carry no C sources).

Nothing is built or executed: files are downloaded, checked against the sha256
in requirements.lock, and unpacked with tarfile's 'data' filter.
Uses PIP_INDEX_URL if set (company mirror), else https://pypi.org/simple."""
import hashlib, json, os, re, sys, tarfile, urllib.parse, urllib.request

def fetch(req):
  """urlopen restricted to https, so a hostile index cannot hand us file:// or ftp:// URLs."""
  url = req if isinstance(req, str) else req.full_url
  if not url.startswith("https://"):
    sys.exit(f"refusing non-https URL: {url}")
  return urllib.request.urlopen(req)  # nosemgrep: dynamic-urllib-use-detected

root = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
index = os.environ.get("PIP_INDEX_URL", "https://pypi.org/simple").rstrip("/")
out = os.path.join(root, "security", "dep-sources")

lock = open(os.path.join(root, "requirements.lock")).read()
for block in re.split(r"\n(?=\S)", lock):
  m = re.match(r"([A-Za-z0-9_.\-]+)==(\S+)", block)
  if not m:
    continue
  name, version = m.groups()
  hashes = set(re.findall(r"--hash=sha256:([0-9a-f]{64})", block))
  req = urllib.request.Request(f"{index}/{name.lower().replace('_', '-')}/",
                               headers={"Accept": "application/vnd.pypi.simple.v1+json"})
  files = json.load(fetch(req))["files"]
  norm = name.lower().replace("-", "_").replace(".", "_")
  want = [f for f in files if f["filename"].endswith(".tar.gz")
          and f["filename"].lower().replace("-", "_").startswith(f"{norm}_{version}.")]
  if not want:
    sys.exit(f"{name}=={version}: no sdist in index")
  f = want[0]
  data = fetch(urllib.parse.urljoin(index + "/" + name + "/", f["url"])).read()
  digest = hashlib.sha256(data).hexdigest()
  if digest not in hashes:
    sys.exit(f"{f['filename']}: sha256 {digest} not in requirements.lock")
  dest = os.path.join(out, f"{name}-{version}")
  os.makedirs(dest, exist_ok=True)
  tmp = dest + ".tar.gz"
  with open(tmp, "wb") as fh:
    fh.write(data)
  # filter="data" rejects absolute paths, ".." escapes, links outside dest, devices and setuid bits
  with tarfile.open(tmp) as tf:  # nosemgrep: tarfile-extractall-traversal
    tf.extractall(dest, filter="data")
  os.remove(tmp)
  print("ok", f["filename"], digest)
