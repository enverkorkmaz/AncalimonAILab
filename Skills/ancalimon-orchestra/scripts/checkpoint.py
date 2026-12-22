"""Conductor-only, explicit-path local checkpoints for Orchestra."""
import argparse
from pathlib import Path
import subprocess


def git(*args):
    return subprocess.check_output(
        ["git", "--literal-pathspecs", *args], encoding="utf-8"
    ).rstrip("\n")


def checkpoint(base, message, paths):
    if git("rev-parse", "--show-prefix") or git("rev-parse", "HEAD") != base:
        raise ValueError("Depo kökünü ve başlangıç SHA değerini kontrol et")
    if git("diff", "--cached", "--name-only", "-z"):
        raise ValueError("İndekste bekleyen değişiklikler var")
    if not paths or len(set(paths)) != len(paths):
        raise ValueError("Benzersiz dosya yolları gerekli")
    for name in paths:
        path = Path(name)
        parts = name.casefold().split("/")
        if (path.anchor or path.as_posix() != name or ".." in parts
                or not path.is_file() or path.resolve() != Path.cwd() / path
                or any(p in {"brain", ".git", ".runtime", ".codex", "sessions"}
                       or p.startswith(".env") for p in parts)
                or path.suffix.lower() in {".db", ".sqlite", ".pem", ".key", ".log"}):
            raise ValueError(f"Geçersiz veya özel yol: {name}")
    # One index writer. Never reset somebody else's work after a failed hook.
    git("add", "--", *paths)
    staged = set(git("diff", "--cached", "--name-only", "-z").split("\0")[:-1])
    if staged != set(paths) or git("rev-parse", "HEAD") != base:
        raise ValueError("İndeks kapsamı veya taban değişti, indeksi incele")
    git("diff", "--cached", "--check")
    tree = git("write-tree")
    git("commit", "-m", message)
    head = git("rev-parse", "HEAD")
    if git("show", "-s", "--format=%P %T", head) != f"{base} {tree}":
        raise RuntimeError(f"Beklenmeyen commit, devam etmeden incele: {head}")
    return head


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("-m", required=True)
    parser.add_argument("paths", nargs="+")
    args = parser.parse_args()
    try:
        print(checkpoint(args.base, args.m, args.paths))
    except (ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")
