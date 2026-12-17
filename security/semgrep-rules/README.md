Put the Semgrep registry rule packs here (not committed):

    p_default.yml  p_security-audit.yml  p_python.yml

They were downloaded on 2026-12-15 from `https://semgrep.dev/c/p/<name>` (p/default, p/security-audit, p/python); `SHA256SUMS` lists the
exact files the scan report was produced with. Download them outside the company network, check them with
`sha256sum -c SHA256SUMS`, and bring them in through your normal channel; or point `SEMGREP_RULES_DIR` at another directory.

They are not in git because p_default.yml quotes a sample Slack webhook URL, which GitHub push protection (and most secret
scanners) reject. Rules are under the Semgrep Rules License v1.0 (internal use).
