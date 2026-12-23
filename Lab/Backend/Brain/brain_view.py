"""Read-only local view of AncalimonBrain's real sources and accepted receipts.

The installed Brain runtime owns privacy, link parsing and receipt evidence.
This adapter does not create a second knowledge store or call a model.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
import importlib
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import sys
from urllib.parse import urlsplit

CLI = Path(os.environ.get("AVENOX_BEYIN_CLI", Path(__file__).resolve().parents[5] / "AncalimonAILab" / "Brain" / "beyin.py"))

ROOTS = {"knowledge", "notes"}
COMPANION = {"Last-Session.md", "Threads.md", "Kurallar.md"}
MAX_NOTES = 1000
MAX_BYTES = 512 * 1024


class BrainUnavailable(Exception):
    pass


@lru_cache(maxsize=1)
def runtime():
    scripts = CLI.resolve().parent / ".claude" / "scripts"
    if not CLI.is_file() or not scripts.is_dir():
        raise BrainUnavailable("AncalimonBrain bağlantısı bulunamadı.")
    sys.path.insert(0, str(scripts))
    try:
        return tuple(importlib.import_module(name) for name in (
            "beyin_v3", "beyin_v3_sync", "beyin_v3_lint", "beyin_v3_recap",
            "beyin_v3_projections", "beyin_v3_writelog"))
    except ImportError as exc:
        raise BrainUnavailable("Brain okuma altyapısı bulunamadı.") from exc


def identity(source):
    return hashlib.sha256(source.encode("utf-8")).hexdigest()[:24]


def safe_url(value):
    if not isinstance(value, str) or len(value) > 2048 or any(c.isspace() or ord(c) < 32 for c in value):
        return False
    try:
        url = urlsplit(value)
        return url.scheme in ("http", "https") and bool(url.hostname) and url.username is None and url.password is None
    except ValueError:
        return False


def resolve_note(source, target, names, wiki=False):
    """Resolve a real relative source or a unique Obsidian name, never guess an ambiguous one."""
    if not target or "\\" in target or "\x00" in target or target.startswith("/") or ":" in target:
        return None
    target = target if target.casefold().endswith(".md") else target + ".md"
    relative = posixpath.normpath(posixpath.join(posixpath.dirname(source), target))
    exact = [name for name in names if name.casefold() == relative.casefold()]
    if len(exact) == 1:
        return exact[0]
    if wiki and not target.startswith("."):
        # Obsidian vault-relative path or unique basename.
        direct = [name for name in names if name.casefold() == target.casefold()]
        if len(direct) == 1:
            return direct[0]
        if "/" not in target:
            base = [name for name in names if PurePosixPath(name).name.casefold() == target.casefold()]
            if len(base) == 1:
                return base[0]
    return None


def preview(body):
    lines = [line.strip() for line in body.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    return re.sub(r"\s+", " ", " ".join(lines))[:260]


@dataclass
class Note:
    source: str
    title: str
    kind: str
    updated: str
    body: str
    metadata: dict
    digest: str

    def summary(self):
        status = self.metadata.get("status", "")
        if not isinstance(status, str):
            status = ""
        if self.body.lstrip().casefold().startswith("tarihsel kayıt"):
            status = "historical"
        return dict(id=identity(self.source), source=self.source, title=self.title,
                    kind=self.kind, updated=self.updated, preview=preview(self.body),
                    status=status, visibility=self.metadata.get("visibility", "internal"))


class BrainReader:
    def __init__(self):
        self.root = CLI.resolve().parent
        self.core, self.sync, self.lint, self.recap, self.projection, self.writelog = runtime()
        try:
            settings = json.loads((self.root / ".beyin-runtime.json").read_text(encoding="utf-8-sig"))
            self.state = Path(settings["state"])
            self.allowed = self.recap.source_filter(self.root, self.state)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise BrainUnavailable("Brain yerel çalışma durumu okunamadı.") from exc

    def paths(self):
        for folder in sorted(ROOTS):
            directory = self.root / folder
            if directory.is_dir() and not self.core._path_redirected(directory):
                for current, dirs, files in os.walk(directory, followlinks=False):
                    parent = Path(current)
                    dirs[:] = [name for name in dirs if not name.startswith(".")
                               and not self.core.sensitive_excluded(name)
                               and not self.core._path_redirected(parent / name)
                               and not self.core.inside_nested_checkout(self.root, parent / name)]
                    for name in files:
                        if name.casefold().endswith(".md"):
                            yield parent / name
        # Expose current handoff sources explicitly, without scanning companion archives.
        for folder in self.root.iterdir():
            if folder.is_dir() and folder.name.casefold().endswith("companion") and not self.core._path_redirected(folder):
                for name in sorted(COMPANION):
                    yield folder / name

    def note(self, path):
        source = path.relative_to(self.root).as_posix()
        if not self.allowed(source) or self.core.inside_nested_checkout(self.root, path):
            return None
        try:
            with path.open("rb") as stream:
                raw = stream.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                return None
            meta, body, _, conflict = self.sync._parse_frontmatter(raw.decode("utf-8-sig"))
            if (conflict or self.core.effective_visibility(meta) not in ("public", "internal")
                    or self.core._untrusted(meta) or self.core._rejected_inference(meta)
                    or meta.get("kind") in ("receipt-index", "receipt")):
                return None
            title = meta.get("title")
            if not isinstance(title, str) or not title.strip():
                heading = re.search(r"^#\s+(.+)$", body, re.M)
                title = heading.group(1).strip() if heading else path.stem.replace("-", " ")
            kind = meta.get("kind", "note")
            if not isinstance(kind, str):
                kind = "note"
            if source.startswith("knowledge/connections/"):
                kind = "connection"
            elif source.startswith("knowledge/") and kind == "note":
                kind = "knowledge"
            elif source.split("/")[0] not in ROOTS:
                kind = "companion"
            updated = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat()
            return Note(source, title[:180], kind, updated, body, meta, hashlib.sha256(raw).hexdigest())
        except (OSError, ValueError, TypeError, RecursionError):
            return None

    def notes(self):
        notes = {}
        for path in self.paths():
            note = self.note(path)
            if note:
                notes[note.source] = note
                if len(notes) >= MAX_NOTES:
                    break
        # Use the human-authored index labels for unheaded knowledge notes.
        index = notes.get("knowledge/index.md")
        if index:
            for link in self.lint.extract_markdown_links(index.body):
                target = resolve_note(index.source, link["file_target"], notes)
                if target and link.get("display"):
                    note = notes[target]
                    if note.title == PurePosixPath(target).stem.replace("-", " "):
                        note.title = link["display"][:180]
        return notes

    def references(self, note, names):
        """Only attach graph edges to visible, unambiguous sources; external URLs stay references."""
        refs = {}
        for wiki, links in ((False, self.lint.extract_markdown_links(note.body)),
                            (True, self.lint.extract_wikilinks(note.body))):
            for link in links:
                target = resolve_note(note.source, link["file_target"], names, wiki)
                if target and target != note.source:
                    refs[target] = dict(id=identity(target), source=target, label=link.get("display") or target)
                elif not wiki and posixpath.normpath(posixpath.join(posixpath.dirname(note.source), link["file_target"])).startswith("../"):
                    # A written reference may name an external project file. Display its label/path,
                    # but never follow it or expose arbitrary filesystem reads through this API.
                    raw = link["file_target"]
                    refs[raw] = dict(id=None, source=raw, label=link.get("display") or raw)
        external = {}
        for url in re.findall(r"https?://[^\s<>\"'\])]+", note.body):
            url = url.rstrip(".,;:")
            if safe_url(url):
                external[url] = dict(url=url)
        return list(refs.values()), list(external.values())[:100]

    def receipts(self, notes):
        """Use Brain's accepted receipt reader and write evidence, including privacy withholding."""
        store = self.core.MemoryStore(self.state, self.root, read_only=True, busy_timeout=1)
        with store._connect() as db:
            result = self.projection.recent_receipts(db, days=365, limit=100, vault=self.root,
                source_allowed=self.allowed, evidence_status=lambda event: self.writelog.snapshot_status(store, event))
        items = []
        for item in result.get("items", []):
            refs = [dict(id=identity(ref) if ref in notes else None, source=ref)
                    for ref in item.get("refs", [])]
            items.append(dict(id=identity(item["source"]), source=item["source"], created_at=item["created_at"],
                summary=item["summary"], evidence=item.get("write_evidence", "unknown"), refs=refs,
                links=[url for url in item.get("links", []) if safe_url(url)],
                withheld=bool(item.get("summary_withheld"))))
        return items, result.get("total", len(items))

    def catalog(self):
        notes = self.notes()
        edges = []
        for note in notes.values():
            refs, _ = self.references(note, notes)
            edges.extend(dict(source=identity(note.source), target=ref["id"]) for ref in refs if ref["id"])
        receipts, total = self.receipts(notes)
        # A receipt is a historical agent claim; its write evidence is reported separately.
        return dict(notes=[n.summary() for n in sorted(notes.values(), key=lambda n: n.updated, reverse=True)],
                    edges=edges, receipts=receipts, receipt_total=total,
                    truncated=len(notes) >= MAX_NOTES, refreshed_at=datetime.now(timezone.utc).isoformat())

    def detail(self, note_id):
        if not re.fullmatch(r"[0-9a-f]{24}", note_id):
            return None
        notes = self.notes()
        note = next((n for n in notes.values() if identity(n.source) == note_id), None)
        if note is None:
            return None
        refs, links = self.references(note, notes)
        return dict(**note.summary(), body=note.body, sha256=note.digest, refs=refs, links=links)
