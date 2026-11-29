#!/usr/bin/env python3
"""Build the versioned, machine-readable knowledge manifest (knowledge-manifest/1).

Reads the YAML frontmatter of content/**/*.md and writes a deterministic JSON
file. The output lives at quartz/static/knowledge-manifest.json, which Quartz's
Static emitter copies to public/static/, so it is served at
/static/knowledge-manifest.json. RSS (/index.xml) and the sitemap come from
Quartz's ContentIndex plugin and are not regenerated here.

Stdlib only. Only the explicit field allowlist below is ever emitted; no other
frontmatter key or body text reaches the output (the body contributes a sha256
only). See docs/knowledge-manifest.md for the schema and the review step.

Usage:
  python3 -I scripts/build_manifest.py
  python3 -I scripts/build_manifest.py --content DIR --out FILE --base-url URL

Exit codes: 0 success, 1 duplicate id or template placeholder id (nothing
written), 2 bad input.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

SCHEMA = "knowledge-manifest/1"
REPO = Path(__file__).resolve().parent.parent
DEFAULT_CONTENT = REPO / "content"
DEFAULT_OUT = REPO / "quartz" / "static" / "knowledge-manifest.json"
QUARTZ_CONFIG = REPO / "quartz.config.ts"
# Mirrors quartz.config.ts ignorePatterns (directory segments only).
IGNORED_DIRS = frozenset({"private", "templates", ".obsidian"})

KEY_LINE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*)\s*:\s*(.*)$")
# The `id:` value shipped in templates/article.md and templates/project-showcase.md.
# A note copied from a template without editing its id must not reach the
# manifest. tests/test_build_manifest.py asserts the templates still carry this value.
PLACEHOLDER_ID = "replace-with-stable-kebab-slug"
# Tolerates what the minimal parser can leave behind: any case, surrounding
# whitespace, matching quotes kept by `'x' # comment`, a trailing comment.
PLACEHOLDER_RE = re.compile(
    r"([\"']?)" + re.escape(PLACEHOLDER_ID) + r"\1\s*(?:#.*)?", re.IGNORECASE
)
# Byte-for-byte copies of sync-from-vault.py RETRACTED_FLAG / RETRACTED_STATUS.
# They run on the raw frontmatter text (never the parsed dict) so quotes, case,
# trailing `# comment`, key case and duplicate keys behave exactly as in the
# sync script: whatever sync prunes, the manifest tombstones.
RETRACTED_FLAG = re.compile(
    r"^retracted:[ \t]*([\"']?)(true|yes)\1[ \t]*(?:#.*)?$", re.M | re.I
)
RETRACTED_STATUS = re.compile(
    r"^status:[ \t]*([\"']?)retracted\1[ \t]*(?:#.*)?$", re.M | re.I
)


@dataclass
class Note:
    id: str
    rel: str  # posix path relative to the content dir
    fm: dict
    body: str
    retracted: bool = False


# ---------------------------------------------------------------- frontmatter

def split_frontmatter(text: str) -> tuple[list[str], str]:
    """Return (frontmatter lines, body). Text must already be LF-normalised."""
    lines = text.split("\n")
    if not lines or lines[0].rstrip() != "---":
        return [], text
    for i in range(1, len(lines)):
        if lines[i].rstrip() == "---":
            return lines[1:i], "\n".join(lines[i + 1:])
    return [], text  # unterminated block: treat as no frontmatter


def _strip_comment(v: str) -> str:
    """Drop a trailing ` # comment`. A quoted value ends at its closing quote, so
    a `#` inside the quotes is kept. Mirrors sync-from-vault.py _strip_comment."""
    if v[:1] in ("\"", "'"):
        end = v.find(v[0], 1)
        return v[: end + 1] if end != -1 else v
    if " #" in v:
        return v.split(" #", 1)[0].strip()
    return v


def _scalar(raw: str):
    # Comment first, then quotes: `"true" # awaiting review` must read as true, not
    # as the literal string `"true"`, before draft/publish/status/visibility checks.
    v = _strip_comment(raw.strip())
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    if v in ("", "~", "null", "Null", "NULL"):
        return None
    if v.lower() == "true":
        return True
    if v.lower() == "false":
        return False
    return v


def _is_list_item(line: str, key: str) -> bool:
    """A continuation line of a `key:` block list. Indented `  - item` lines are
    accepted for every key. For `supersedes` only, unindented `- item` lines are
    accepted too (standard YAML); the block ends at the next top-level key."""
    if line[:1] in (" ", "\t") and line.lstrip().startswith("-"):
        return True
    return key == "supersedes" and line.startswith("- ")


def parse_frontmatter(lines: list[str]) -> dict:
    """Minimal parser: `key: scalar`, `key: [a, b]`, and `key:` + `- item` lists."""
    data: dict = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip() or line.lstrip().startswith("#") or line[0] in " \t":
            continue
        m = KEY_LINE.match(line)
        if not m:
            continue
        key, raw = m.group(1), m.group(2)
        if raw.strip() == "":
            items = []
            while i < len(lines) and _is_list_item(lines[i], key):
                items.append(_scalar(lines[i].lstrip()[1:]))
                i += 1
            data[key] = [x for x in items if x is not None] or None
        elif raw.strip().startswith("[") and raw.strip().endswith("]"):
            inner = raw.strip()[1:-1]
            data[key] = [_scalar(x) for x in inner.split(",") if x.strip()]
        else:
            data[key] = _scalar(raw)
    return data


# ---------------------------------------------------------------- helpers

def slug_for(rel: str) -> str:
    """Quartz slug for a content path (mirrors quartz/util/path.ts sluggify and
    simplifySlug). Returns '' for the site root (index.md)."""
    parts = rel.split("/")
    parts[-1] = parts[-1][: -len(".md")]
    segs = []
    for seg in parts:
        seg = re.sub(r"\s", "-", seg).replace("&", "-and-").replace("%", "-percent")
        seg = seg.replace("?", "").replace("#", "")
        segs.append(seg)
    if segs and segs[-1] == "_index":
        segs[-1] = "index"
    if segs and segs[-1] == "index":
        segs = segs[:-1]
    return "/".join(segs)


def url_for(base_url: str, slug: str) -> str:
    origin = base_url if base_url.startswith(("http://", "https://")) else "https://" + base_url
    origin = origin.rstrip("/")
    if not slug:
        return origin + "/"
    return origin + "/" + quote(slug, safe="/-_.~")


def as_str(v) -> str | None:
    return v.strip() if isinstance(v, str) and v.strip() else None


def as_str_list(v) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        v = [v]
    if not isinstance(v, list):
        return []
    return sorted({x.strip() for x in v if isinstance(x, str) and x.strip()})


def is_retracted(lines: list[str]) -> bool:
    """Same decision as sync-from-vault.py audience_of(): matched on the raw
    frontmatter lines with the same regexes."""
    text = "\n".join(lines)
    return bool(RETRACTED_FLAG.search(text) or RETRACTED_STATUS.search(text))


def is_public(fm: dict) -> bool:
    """True only for notes Quartz publishes AND that are meant to be listed.

    Mirrors quartz.config.ts filters: ExplicitPublish needs `publish` true (or the
    string "true"); RemoveDrafts drops `draft` true / "true" (matched
    case-insensitively here, which can only over-exclude). On top of that the
    manifest lists `status: published` notes only and drops any `visibility`
    other than `public` (e.g. unlisted).
    """
    pub = fm.get("publish")
    if not (pub is True or pub == "true"):
        return False
    draft = fm.get("draft")
    if draft is True or (isinstance(draft, str) and draft.strip().lower() == "true"):
        return False
    if as_str(fm.get("status")) != "published":
        return False
    vis = fm.get("visibility")
    if vis is not None and as_str(vis) != "public":
        return False
    return True


def configured_base_url(config: Path) -> str:
    m = re.search(r'baseUrl:\s*"([^"]+)"', config.read_text(encoding="utf-8"))
    if not m:
        raise SystemExit(f"error: no baseUrl in {config}; pass --base-url")
    return m.group(1)


# ---------------------------------------------------------------- build

def collect(content: Path) -> list[Note]:
    notes: list[Note] = []
    for path in sorted(content.rglob("*.md")):
        rel = path.relative_to(content).as_posix()
        parts = path.relative_to(content).parts
        # Quartz globs with dot:false (hidden files and directories are never
        # built) and ignorePatterns; both mean the note is not on the site.
        if any(part.startswith(".") for part in parts):
            continue
        if any(part in IGNORED_DIRS for part in parts[:-1]):
            continue
        text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
        lines, body = split_frontmatter(text)
        fm = parse_frontmatter(lines)
        note_id = as_str(fm.get("id"))
        if note_id is None:
            print(f"warning: skipping {rel}: no id in frontmatter", file=sys.stderr)
            continue
        notes.append(Note(id=note_id, rel=rel, fm=fm, body=body, retracted=is_retracted(lines)))
    return notes


def placeholder_notes(notes: list[Note]) -> list[Note]:
    """Notes that would be emitted (public or tombstone) still carrying the
    template placeholder id. Unpublished notes are not considered, so they
    cannot block the build."""
    return [
        n for n in notes
        if PLACEHOLDER_RE.fullmatch(n.id) and (n.retracted or is_public(n.fm))
    ]


def duplicate_ids(notes: list[Note]) -> dict[str, list[str]]:
    counts = Counter(n.id for n in notes)
    return {
        nid: sorted(n.rel for n in notes if n.id == nid)
        for nid, count in sorted(counts.items())
        if count > 1
    }


def build_entries(notes: list[Note], base_url: str) -> list[dict]:
    # Retracted notes stay as tombstones (id only, no URL/hash/provenance).
    # Everything else must be something the site publishes (see is_public);
    # unpublished notes contribute nothing, not even to superseded_by.
    notes = [n for n in notes if n.retracted or is_public(n.fm)]
    superseded_by: dict[str, set[str]] = {}
    for n in notes:
        if n.retracted:
            continue  # a tombstone does not supersede anything
        for target in as_str_list(n.fm.get("supersedes")):
            superseded_by.setdefault(target, set()).add(n.id)

    entries: list[dict] = []
    for n in notes:
        if n.retracted:
            entries.append({"id": n.id, "status": "retracted"})
            continue
        fm = n.fm
        entries.append({
            "canonical_revision": as_str(fm.get("canonical_revision")),
            "canonical_source": as_str(fm.get("canonical_source")),
            "id": n.id,
            "path": n.rel,
            "sha256": hashlib.sha256(n.body.encode("utf-8")).hexdigest(),
            "status": as_str(fm.get("status")),
            "superseded_by": sorted(superseded_by.get(n.id, set())),
            "supersedes": as_str_list(fm.get("supersedes")),
            "title": as_str(fm.get("title")),
            "url": url_for(base_url, slug_for(n.rel)),
        })
    entries.sort(key=lambda e: e["id"])
    return entries


def render(entries: list[dict]) -> bytes:
    doc = {"entries": entries, "schema": SCHEMA}
    return (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode("utf-8")


def run(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build the knowledge manifest (knowledge-manifest/1).")
    ap.add_argument("--content", type=Path, default=DEFAULT_CONTENT, help="content directory")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="output JSON file")
    ap.add_argument("--base-url", default=None, help="site base URL (default: quartz.config.ts)")
    args = ap.parse_args(argv)

    if not args.content.is_dir():
        print(f"error: content directory not found: {args.content}", file=sys.stderr)
        return 2
    base_url = args.base_url or configured_base_url(QUARTZ_CONFIG)

    notes = collect(args.content)
    placeholders = placeholder_notes(notes)
    if placeholders:
        for n in placeholders:
            print(
                f"error: {n.rel}: id {PLACEHOLDER_ID!r} is the template placeholder; "
                "replace it with a stable kebab-case id",
                file=sys.stderr,
            )
        return 1
    dups = duplicate_ids(notes)
    if dups:
        for nid, paths in dups.items():
            print(f"error: duplicate id {nid!r} in: {', '.join(paths)}", file=sys.stderr)
        return 1

    entries = build_entries(notes, base_url)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(render(entries))
    print(f"wrote {len(entries)} entries to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(run())
