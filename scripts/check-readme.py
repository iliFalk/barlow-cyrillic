#!/usr/bin/env python3
"""Check a local README against repo-edit-convention, before the push.

scripts/sweep-audit.py reads the README from GitHub, so a local edit is invisible
to it. This script reuses its head parser, its limits and its patterns on a file
on disk, and prints the head sentence that the GitHub description must repeat.

    python3 scripts/check-readme.py README.md
    python3 scripts/check-readme.py README.md docs/development.md

Exit 0 = the file would pass, 1 = findings.
"""
import importlib.util
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_audit():
    """The audit module, loaded from this skill's scripts directory."""
    spec = importlib.util.spec_from_file_location("sweep_audit", HERE / "sweep-audit.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(path: Path, audit):
    """Return (findings, warnings, head sentence) for one local file."""
    text = path.read_text(encoding="utf-8")
    findings = []
    warnings = []
    sentence, count, words, bullets, block = audit.head(text)
    if not text.startswith("# "):
        findings.append("no H1")
    if count > 1:
        findings.append(f"head paragraph = {count} sentences")
    if words > audit.MAX_WORDS:
        findings.append(f"head sentence = {words} words")
    if len(bullets) < audit.LABELS:
        findings.append(f"{len(bullets)} labelled bullets, want {audit.LABELS}")
    if bullets:
        last = bullets[-1]
        if not re.search(r"`[^`]+`", last) and not re.search(r"\]\([^)]+\)", last):
            findings.append("the last bullet (how to start) carries neither a command nor a link")
    hits = sorted({w for w in audit.JARGON if re.search(rf"\b{re.escape(w)}\b", block, re.I)})
    if hits:
        warnings.append("jargon in the head: " + ", ".join(hits))
    lines = text.splitlines()
    if len(lines) > audit.MAX_LINES:
        findings.append(f"README is {len(lines)} lines, cap is {audit.MAX_LINES}")
    if len(text) > audit.MAX_CHARS:
        findings.append(f"README is {len(text)} characters, cap is {audit.MAX_CHARS}")
    top = lines[:audit.SHOT_WITHIN]
    has_picture = any(re.search(r"!\[[^\]]*\]\([^)]+\)|<img\s", line) for line in top)
    has_block = any(line.lstrip().startswith("```") for line in top)
    if not has_picture and not has_block:
        findings.append(f"no screenshot or code block in the first {audit.SHOT_WITHIN} lines")
    labels = [re.sub(r"^[\s\-**>]+|[*_]+", "", b).strip() for b in bullets]
    if [b for b in labels if re.match(r"(why|warum|зачем)\b", b, re.I)]:
        findings.append("a 'Why' bullet is back: fold the reason into 'What it does'")
    if not [b for b in labels if re.match(r"(what it needs|was es braucht|что нужно)\b", b, re.I)]:
        findings.append("no 'What it needs' bullet in the head")
    for pattern in audit.SECRETS:
        hit = re.search(pattern, text)
        if hit:
            findings.append(
                f"credential shape at line {text[:hit.start()].count(chr(10)) + 1}: {pattern}"
            )
    return findings, warnings, sentence


def main(argv):
    paths = [Path(argument) for argument in argv] or [Path("README.md")]
    audit = load_audit()
    bad = 0
    for path in paths:
        if not path.is_file():
            print(f"FAIL {path}\n       no such file")
            bad += 1
            continue
        findings, warnings, sentence = check(path, audit)
        for warning in warnings:
            print(f"warn {path}: {warning}")
        if findings:
            bad += 1
            print(f"FAIL {path}")
            for finding in findings:
                print(f"       {finding}")
        else:
            print(f"ok   {path}")
        if sentence:
            print(f"       description must be: {sentence}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
