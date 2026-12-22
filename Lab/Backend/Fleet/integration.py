"""Git operations for independent writers and one tested integration branch."""
import asyncio
import os
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ALLOWED = {"main.tsx", "Fleet.tsx", "style.css", "fleet.css", "server.py"}


def source_path(folder, name):
    """Translate a Fleet file ID in the checkout being built or edited."""
    if name not in ALLOWED:
        raise ValueError("İzin verilmeyen dosya")
    moved = Path("Lab/Frontend") / name
    if name != "server.py" and (folder / moved).exists():
        return moved.as_posix()
    return name


def source_map(folder):
    return {name: source_path(folder, name) for name in sorted(ALLOWED)}


async def command(folder, *args, timeout=120):
    proc = await asyncio.create_subprocess_exec(
        *args, cwd=folder, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        stdin=asyncio.subprocess.DEVNULL, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    try:
        out, err = await asyncio.wait_for(proc.communicate(), timeout)
    except BaseException:
        if proc.returncode is None:
            proc.kill()
            await proc.wait()
        raise
    if proc.returncode:
        raise RuntimeError((err or out).decode("utf8", "replace")[-1500:] or f"Çıkış {proc.returncode}")
    return out.decode("utf8", "replace").rstrip()


async def git(folder, *args):
    return await command(folder, "git", "-c", "safe.directory=" + ROOT.as_posix(),
                         "-c", "safe.directory=" + folder.as_posix(), *args)


def scopes(plan):
    paths = [item["file"] for item in plan["lanes"]]
    if not paths or len(set(paths)) != len(paths) or not set(paths) <= ALLOWED:
        raise ValueError("Her ajan ayrı ve izinli bir dosya almalı")
    return paths


class Integration:
    def __init__(self, run, emit):
        self.run = run
        self.emit = emit
        self.branch = f"fleet/run-{run['id']}-{secrets.token_hex(3)}"
        self.folder = ROOT / ".runtime" / self.branch
        self.target = self.folder / "merged"

    def log(self, kind, text):
        self.emit(self.run, kind, text)

    async def clean_base(self):
        if await git(ROOT, "branch", "--show-current") != "main":
            raise RuntimeError("Ana dal main değil")
        if await git(ROOT, "status", "--porcelain"):
            raise RuntimeError("Çalışma ağacı değişti. Yerel değişiklikler korundu.")
        return await git(ROOT, "rev-parse", "HEAD")

    async def prepare(self, count):
        self.base = await self.clean_base()
        self.run.update(base=self.base, branch=self.branch)
        self.log("stage", "Hazırlık · " + self.base[:9])
        self.folder.mkdir(parents=True)
        await git(ROOT, "worktree", "add", "-b", self.branch, str(self.target), self.base)
        await self.test(self.target, "Temel sürüm")
        for n in range(1, count + 1):
            i = str(n)
            await git(ROOT, "worktree", "add", "--detach", str(self.folder / i), self.base)

    async def collect(self, agent, path):
        folder = self.folder / agent["lane"]
        path = source_path(folder, path)
        if await git(folder, "rev-parse", "HEAD") != self.base:
            raise RuntimeError("Ajan çalışma alanının temel sürümü değişti")
        tracked = (await git(folder, "diff", "--name-only", self.base)).splitlines()
        other = await git(folder, "ls-files", "--others", "--exclude-standard")
        file = folder / path
        if (tracked != [path] or other or not file.is_file() or file.is_symlink()
                or file.resolve() != folder.resolve() / path):
            raise RuntimeError(f"{agent['role']} · beklenen tek değişiklik {path}, bulunan {tracked} {other}")
        await git(folder, "diff", "--check", self.base)
        await git(folder, "add", "--", path)
        await git(folder, "commit", "-m", f"Fleet {self.run['id']} · {path}")
        sha = await git(folder, "rev-parse", "HEAD")
        if await git(folder, "diff", "--name-only", self.base, sha) != path:
            raise RuntimeError("Commit kapsam dışı")
        agent["commit"] = sha
        stats = await git(folder, "diff", "--numstat", self.base, sha, "--", path)
        added, deleted, _ = stats.split("\t", 2)
        agent.update(files=1, added=int(added) if added.isdecimal() else None,
                     deleted=int(deleted) if deleted.isdecimal() else None)
        patch = await git(folder, "diff", "--no-ext-diff", "--no-color", self.base, sha, "--", path)
        self.log("patch", f"{agent['role']} · {path} · {sha[:9]}\n{patch[:4800]}")
        return sha

    async def test(self, folder, label):
        try:
            await self._check(folder, label)
        except Exception:
            self.run["tests"] = "failed"
            raise
        if label == "Birleşik sürüm":
            self.run["tests"] = "passed"

    async def _check(self, folder, label):
        self.log("test", label + " · Git farkı, Python ve TypeScript denetleniyor")
        await git(folder, "diff", "--check", self.base, "HEAD")
        await command(folder, "python" if os.name != "nt" else __import__("sys").executable,
                      "-I", "-m", "py_compile", "server.py", "telemetry.py",
                      *(str(path) for path in (folder / "Lab/Backend").rglob("*.py")))
        await command(folder, "node", str(ROOT / "node_modules/typescript/bin/tsc"), "--noEmit",
                      "--target", "ES2022", "--module", "ESNext", "--moduleResolution",
                      "bundler", "--jsx", "react-jsx", "--skipLibCheck", source_path(folder, "main.tsx"))
        self.log("test", label + " · Vite derlemesi ve tarayıcı testi")
        await command(folder, "node", str(ROOT / "node_modules/vite/bin/vite.js"), "build")
        smoke = ROOT / "Tests/smoke.cjs"
        output = await command(folder, "node", str(smoke if smoke.is_file() else ROOT / "smoke.cjs"))
        self.log("test", label + " · " + output)

    async def merge(self, commits):
        self.log("stage", "Birleştirme · " + self.branch)
        for i, commit in enumerate(commits, 1):
            await git(self.target, "cherry-pick", commit)
            tested = await git(self.target, "rev-parse", "HEAD")
            final = i == len(commits)
            if final:
                self.run["candidate"] = tested
            self.log("stage", "Test · " + tested[:9])
            await self.test(self.target, "Birleşik sürüm" if final else f"Ara sürüm {i}")
            if await git(self.target, "status", "--porcelain"):
                raise RuntimeError("Test sırasında birleşik çalışma alanı değişti")
        if self.run.get("merge") == "manual":
            self.run["decision"] = "manual"
            self.log("stage", f"Test edilen dal elle birleştirme için korundu · {self.branch} · {tested[:9]}")
            return
        if await self.clean_base() != self.base:
            raise RuntimeError("Ana dal ilerledi. Test edilen dal korundu.")
        await git(ROOT, "merge", "--ff-only", tested)
        if await git(ROOT, "rev-parse", "HEAD") != tested:
            raise RuntimeError("Ana dal sürümü doğrulanamadı")
        self.run["merged"] = tested
        self.log("stage", "Ana dala alındı · " + tested[:9])
        for folder in [*(self.folder / str(i) for i in range(1, len(commits)+1)), self.target]:
            try:
                await git(ROOT, "worktree", "remove", str(folder))
            except (RuntimeError, TimeoutError, OSError):
                self.log("warn", "Çalışma alanı korundu · " + folder.name)
