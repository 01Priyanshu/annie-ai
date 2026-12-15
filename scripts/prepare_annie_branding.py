"""Prepare a reversible Annie branding change in Priyanshu's repository only.

This changes operational names; it preserves ownership notices, existing Git
history, saved database paths and cryptographic identifiers. It never pushes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PROTECTED = {
    "LICENSE", "scripts/prepare_annie_branding.py", "tests/test_branding_migration.py",
    ".github/workflows/annie-branding-preview.yml",
}
LEGACY_PATHS = ("sanae.db", "models/voice/sanae")
AUTHOR_NOTICE = re.compile(r"copyright|authored by|written by|created by|original author|upstream author", re.I)


def operational_name(text: str) -> str:
    text = text.replace("start_sanae.bat", "start_annie_core.bat").replace("sanae.bat", "annie_core.bat")
    # Only the Python engine directory gets the internal package suffix.
    text = re.sub(r"^sanae(?=/|$)", "__ANNIE_ENGINE__", text)
    return text.replace("SANAE", "ANNIE").replace("Sanae", "Annie").replace("sanae", "annie").replace("__ANNIE_ENGINE__", "annie_core")


def runtime_text(text: str, python_names: bool = True) -> str:
    text = text.replace("start_sanae.bat", "start_annie_core.bat").replace("sanae.bat", "annie_core.bat")
    # Spoken names, regexes, HTTP headers and filenames use Annie; Python imports
    # and source paths use annie_core. They must not be conflated.
    if python_names:
        text = re.sub(r"(?<![\w./])sanae\.(?!log\b|db\b|py\b|onnx\b|ya?ml\b|json\b|md\b|toml\b|txt\b|bat\b|ps1\b)", "__ANNIE_ENGINE__.", text)
        text = re.sub(r"\b(from|import) sanae\b", r"\1 __ANNIE_ENGINE__", text)
    text = text.replace("\\sanae\\", "/__ANNIE_ENGINE__/")
    text = re.sub(r"(?<![\w/])sanae/(?=[\w.*-])", "__ANNIE_ENGINE__/", text)
    text = re.sub(r"(?<!\w)sanae/(?=[\w/.-]+\.py\b)", "__ANNIE_ENGINE__/", text)
    return text.replace("SANAE", "ANNIE").replace("Sanae", "Annie").replace("sanae", "annie").replace("__ANNIE_ENGINE__", "annie_core")


def rewrite_text(path: str, text: str) -> str:
    if path in PROTECTED:
        return text
    if path == "CREDITS.md":
        lines = text.splitlines(keepends=True)
        return "".join(
            "The implementation package uses the Annie-specific name " + chr(96) + "annie_core" + chr(96)
            + "; the public launchers use " + chr(96) + "python -m annie" + chr(96)
            + ". Existing database and encryption identifiers remain compatible.\n"
            if line.startswith("The underlying implementation package") else line
            for line in lines)
    result = []
    for line in text.splitlines(keepends=True):
        if AUTHOR_NOTICE.search(line) or re.search(r"assert\s+([\"'])Sanae\1\s+not in", line):
            result.append(line)
            continue
        if path.endswith("credstore.py") and re.match(r"\s*PREFIX\s*=", line):
            result.append(line)
            continue
        if path.endswith("vault.py") and re.match(r"\s*HELLO_NAME\s*=", line):
            result.append(line)
            continue
        saved = []
        def protect(match):
            saved.append(match.group(0))
            return "__ANNIE_PRESERVE_" + str(len(saved) - 1) + "__"
        # Do not change encrypted vault bytes, Windows credential targets or the existing DB location.
        line = re.sub(r"\b[bB]([\"']).*?\1", protect, line)
        line = re.sub(r"([\"'])Sanae/.*?\1", protect, line)
        if path.endswith("backup.py"):
            line = re.sub(r"sanae-", protect, line)
        else:
            line = re.sub(r"sanae-(?=\d{4}-|\{|\*)", protect, line)
        for old_path in LEGACY_PATHS:
            if old_path in line:
                saved.append(old_path)
                line = line.replace(old_path, "__ANNIE_PRESERVE_" + str(len(saved) - 1) + "__")
        line = runtime_text(line, python_names=not path.endswith((".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".kt", ".html")))
        for index, value in enumerate(saved):
            line = line.replace("__ANNIE_PRESERVE_" + str(index) + "__", value)
        if path in {"config.yaml", "persona.yaml", "personal.example.yaml"}:
            line = re.sub(r"\bManas Khare\b", "Priyanshu Patra", line)
            line = re.sub(r"\bManas\b", "Priyanshu", line)
        result.append(line)
    rewritten = "".join(result)
    if path == "sanae/backup.py":
        rewritten = rewritten.replace(
            '        return Path(od) / "Annie Backups"',
            '        legacy = Path(od) / "Sanae Backups"\n'
            '        return legacy if legacy.exists() else Path(od) / "Annie Backups"')
    if path == "tests/test_sanae.py":
        # Renaming the package changes lexical order, not clash detection.
        rewritten = re.sub(
            r'== (\["config.yaml", "data2/x.txt", "annie_core/new.py",\s*"annie_core/server.py", "tests/new_test.py"\])',
            r'== sorted(\1)', rewritten)
    if path == "README.md" and "Maintained by **Priyanshu Patra**" not in rewritten:
        first, separator, rest = rewritten.partition("\n")
        rewritten = first + "\n\nMaintained by **Priyanshu Patra** ([01Priyanshu](https://github.com/01Priyanshu)).\n" + rest
    return rewritten


def git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.PIPE)


def prepare(root: Path, apply: bool = False) -> dict:
    root = root.resolve()
    actual = Path(git(root, "rev-parse", "--show-toplevel").decode().strip()).resolve()
    if actual != root:
        raise ValueError("Run from the repository root")
    origin = git(root, "remote", "get-url", "origin").decode().strip()
    if not re.fullmatch(r"(?:https://github\.com/|git@github\.com:)01Priyanshu/hey-annie-full(?:\.git)?", origin, re.I):
        raise ValueError("This migration is restricted to 01Priyanshu/hey-annie-full")
    names = [p.decode("utf-8") for p in git(root, "ls-files", "-z").split(b"\0") if p]
    plan = []
    destinations = set()
    license_bytes = (root / "LICENSE").read_bytes() if (root / "LICENSE").is_file() else None
    for name in names:
        source = root / name
        if source.is_symlink() or not source.is_file():
            continue
        target = name if name in PROTECTED else operational_name(name)
        if target.casefold() in destinations:
            raise ValueError("Two tracked files would have the same destination: " + target)
        destinations.add(target.casefold())
        if target != name and (root / target).exists():
            raise ValueError("Rename destination already exists: " + target)
        old = source.read_bytes()
        new = old
        if b"\0" not in old:
            try:
                new = rewrite_text(name, old.decode("utf-8")).encode("utf-8")
            except UnicodeDecodeError:
                pass
        if target != name or new != old:
            plan.append((name, target, old, new))
    if apply:
        # The original content of every changed file is already held in the plan.
        # Git preserves the pre-migration version; untracked private data is never traversed.
        for name, target, old, new in plan:
            destination = root / target
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(new)
        for name, target, old, new in plan:
            if name != target:
                (root / name).unlink()
        if license_bytes is not None and (root / "LICENSE").read_bytes() != license_bytes:
            raise RuntimeError("Ownership notice changed unexpectedly")
    return {
        "repository": "01Priyanshu/hey-annie-full",
        "applied": apply,
        "files_changed": len(plan),
        "files_renamed": sum(name != target for name, target, old, new in plan),
        "license_sha256": hashlib.sha256(license_bytes).hexdigest() if license_bytes is not None else None,
        "changes": [{"from": name, "to": target} for name, target, old, new in plan],
        "retained": ["ownership and model credits", "Git history", "private DB/voice paths", "vault and credential identifiers"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = prepare(ROOT, args.apply)
    if args.report:
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "changes"}, indent=2))


if __name__ == "__main__":
    main()
