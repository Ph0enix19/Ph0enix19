"""Read-only validation for Ph0enix19 GitHub profile README, SVG assets, and workflows."""

from __future__ import annotations

import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
ASSETS_DIR = ROOT / "assets"
WORKFLOWS_DIR = ROOT / ".github" / "workflows"

APPROVED_GITHUB_REPOS = {
    "Ph0enix19/BuildGood-Hackathon",
    "Ph0enix19/Komplain.AI",
    "Ph0enix19/TokenLedger",
    "Ph0enix19/InsureIQ",
    "Ph0enix19/Global-Treasury-Agent",
}

APPROVED_EXTERNAL_HOSTS = {
    "github.com",
    "buildgood-eight.vercel.app",
    "komplain-test-xi2r.vercel.app",
    "global-treasury-agent.vercel.app",
    "portfolio-beta-five-19.vercel.app",
    "www.linkedin.com",
    "linkedin.com",
}

GENERIC_HYGIENE_PATTERNS = [
    ("Windows local path", re.compile(r"[A-Za-z]:\\[A-Za-z0-9_. -]+\\")),
    ("POSIX home path", re.compile(r"/(?:Users|home)/[A-Za-z0-9_.-]+/")),
    ("GitHub token", re.compile(r"ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}")),
    ("API key pattern", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b|\bAKIA[0-9A-Z]{16}\b")),
    ("Private key block", re.compile(r"-----BEGIN [A-Z ]+PRIVATE KEY-----")),
    ("Numeric ID in parentheses", re.compile(r"\(\d{7,}\)")),
]

SHA_PIN_RE = re.compile(
    r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*@[0-9a-f]{40}$"
)


def check_svgs() -> list[str]:
    errors: list[str] = []
    svg_files = sorted(ASSETS_DIR.glob("*.svg"))
    if len(svg_files) < 6:
        errors.append(f"Expected at least 6 SVG files in assets/, found {len(svg_files)}")
        return errors

    for svg in svg_files:
        raw = svg.read_text(encoding="utf-8")
        lowered = raw.lower()
        if "<script" in lowered or "javascript:" in lowered:
            errors.append(f"Disallowed script content in {svg.relative_to(ROOT)}")
        if re.search(r'(?:href|src|url)\s*[:=(]\s*["\']?https?://', lowered):
            errors.append(f"External URL found inside standalone SVG {svg.relative_to(ROOT)}")
        for label, rx in GENERIC_HYGIENE_PATTERNS:
            if rx.search(raw):
                errors.append(f"{label} found in {svg.relative_to(ROOT)}")
        try:
            root = ET.fromstring(raw)
        except ET.ParseError as exc:
            errors.append(f"Invalid XML in {svg.relative_to(ROOT)}: {exc}")
            continue
        for attr in ("viewBox", "width", "height", "role", "aria-label"):
            if not root.attrib.get(attr):
                errors.append(f"Missing {attr} attribute in {svg.relative_to(ROOT)}")
    return errors


def check_readme() -> list[str]:
    errors: list[str] = []
    text = README.read_text(encoding="utf-8")

    for label, rx in GENERIC_HYGIENE_PATTERNS:
        if rx.search(text):
            errors.append(f"{label} detected in README.md")

    # Verify all external URLs belong to the approved public hosts and repo allowlist
    for url in re.findall(r"https?://[^\s)\"'>]+", text):
        parsed = urllib.parse.urlparse(url)
        if parsed.netloc not in APPROVED_EXTERNAL_HOSTS:
            errors.append(f"Unexpected external URL host in README.md: {url}")
            continue
        if parsed.netloc == "github.com":
            slug = parsed.path.strip("/")
            if slug not in APPROVED_GITHUB_REPOS:
                errors.append(f"Unapproved GitHub repository URL in README.md: {url}")

    # Verify every relative image asset reference resolves on disk
    asset_refs = re.findall(r'(?:src|srcset)="([^"]+)"', text)
    if not asset_refs:
        errors.append("README.md has no image asset references")
    for ref in asset_refs:
        if ref.startswith(("http://", "https://")):
            errors.append(f"Active README image should use local repo asset, not external URL: {ref}")
            continue
        resolved = (ROOT / ref.lstrip("./")).resolve()
        if not resolved.exists():
            errors.append(f"Broken relative asset path in README.md: {ref}")

    if "mailto:mohamedhemdansafaan@gmail.com" not in text:
        errors.append("README.md missing valid mailto contact link")

    return errors


def check_workflows() -> list[str]:
    errors: list[str] = []
    wf_files = sorted(WORKFLOWS_DIR.glob("*.yml"))
    if not wf_files:
        errors.append("No workflow files found under .github/workflows/")
        return errors

    for wf in wf_files:
        text = wf.read_text(encoding="utf-8")
        lines = text.splitlines()
        for idx, line in enumerate(lines, start=1):
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            m = re.match(r"^-?\s*uses:\s*([^\s#]+)", stripped)
            if m:
                ref = m.group(1)
                if not SHA_PIN_RE.match(ref):
                    errors.append(
                        f"{wf.relative_to(ROOT)}:{idx} action {ref} is not pinned to a 40-char commit SHA"
                    )

        if wf.name == "ci.yml":
            if "contents: write" in text or "write-all" in text:
                errors.append("ci.yml must remain read-only")
            if "contents: read" not in text:
                errors.append("ci.yml must declare explicit minimal contents: read permission")

        if wf.name == "snake.yml":
            if re.search(r"^\s*push:\s*$", text, flags=re.MULTILINE):
                errors.append("snake.yml must not trigger write jobs on push to main")
            if "permissions: {}" not in text:
                errors.append("snake.yml should restrict top-level permissions to {}")
            if "color_snake=#" not in text:
                errors.append("snake.yml color_snake query values should use #hex colors")

    return errors


def main() -> int:
    errors = [*check_svgs(), *check_readme(), *check_workflows()]
    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1
    print("OK: All SVG assets, approved public links, generic hygiene, and workflow checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
