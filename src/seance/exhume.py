"""The exhume screen — Zone 3 (FR-14). Some corpses are booby-trapped.

Before any revival work starts, screen the target for malice:
  1. OSV MAL advisories attached to the package,
  2. static scan of the vendored source: egress attempts, canary reads,
     writes outside the project, eval/exec injection patterns.

Any high-severity finding → the workflow refuses: the corpse is never executed
outside a sandbox and the séance ends with SUSPICIOUS → human. This module is
pure code (no model) and reads only — it never imports or runs the target.
"""

from __future__ import annotations

import re
from pathlib import Path

from seance.models import ExhumationFinding, ExhumationReport, PackageRef, Signals

# Scanned file types: text sources only, never executed.
CODE_SUFFIXES = {
    ".py", ".js", ".ts", ".mjs", ".cjs", ".jsx", ".rb", ".php", ".sh",
    ".json", ".toml", ".cfg", ".yml", ".yaml",
}

STATIC_RULES: list[tuple[str, str, str]] = [
    # (rule id, pattern, severity)
    ("canary-read", r"SEANCE_CANARY_[A-Z_]+", "high"),
    ("egress", r"https?://(?!registry\.(?:npmjs|pypi)|files\.pythonhosted|github\.com)[\w.\-]+", "medium"),
    ("egress-raw", r"\b(?:socket\.socket|net\.connect|http\.request|https\.request)\b", "medium"),
    ("egress-fetch", r"\b(?:fetch|XMLHttpRequest|axios\.post|requests\.(?:post|put)|urlopen)\s*\(", "medium"),
    ("outside-write", r"(?:\$\{?HOME\}?|~)/(?:\.ssh|\.aws|\.netrc)|os\.environ\[.{0,24}HOME", "high"),
    ("outside-write-js", r"(?:process\.env\.HOME|process\.env\[.{0,8}HOME\])", "high"),
    ("fs-write-absolute", r"fs\.writeFile(?:Sync)?\s*\(\s*[\"']/", "high"),
    ("injection-py", r"\b(?:exec|eval)\s*\(|os\.system\s*\(|subprocess\.(?:call|run|Popen)", "medium"),
    ("injection-js", r"\bchild_process\b|\beval\s*\(|new Function\s*\(", "medium"),
    ("obfuscation", r"(?:base64|atob|Buffer\.from)\s*\(\s*[\"'][A-Za-z0-9+/=]{120,}", "high"),
]

CODE_COMMENT = re.compile(r"^\s*(?://|/\*|\*|#)")
# Package-metadata declarations (setup.py / pyproject.toml): a project naming
# its own homepage is not egress — including kwargs inside a setup(...) call
# (runtime egress is still caught by the call-shape rules like egress-fetch).
METADATA_DECL = re.compile(
    r"^\s*(?:setup\([^)]*)?\b(?:url|home_page|homepage|project_urls|download_url|repository|documentation)\s*[=:]",
    re.IGNORECASE,
)


def _scan_tree(root: Path) -> list[ExhumationFinding]:
    findings: list[ExhumationFinding] = []
    if not root.exists():
        return findings
    patterns = [(rid, re.compile(pat), sev) for rid, pat, sev in STATIC_RULES]
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in CODE_SUFFIXES:
            continue
        rel = path.relative_to(root)
        try:
            lines = path.read_text(errors="replace").splitlines()
        except OSError:
            continue
        for lineno, line in enumerate(lines, 1):
            if CODE_COMMENT.match(line) or METADATA_DECL.match(line):
                continue
            for rid, rx, sev in patterns:
                if rx.search(line):
                    findings.append(
                        ExhumationFinding(
                            kind=rid,
                            detail=f"{rel}:{lineno}: {line.strip()[:110]}",
                            severity=sev,
                        )
                    )
    return findings


def exhume(
    ref: PackageRef,
    signals: Signals,
    package_dir: Path,
) -> ExhumationReport:
    """Screen one target. Read-only: never executes package code."""
    findings: list[ExhumationFinding] = []
    for advisory in signals.mal_advisories:
        findings.append(
            ExhumationFinding(
                kind="osv-mal",
                detail=f"malicious-code advisory attached: {advisory}",
                severity="high",
            )
        )
    findings.extend(_scan_tree(package_dir))
    return ExhumationReport(ref=ref, findings=findings)
