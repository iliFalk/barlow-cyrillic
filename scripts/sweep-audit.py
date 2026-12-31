#!/usr/bin/env python3
"""Audit every iliFalk repo against skill repo-edit-convention.

Read-only. One pass per repo, over the GitHub API:
head shape, description versus the first README sentence, credential scan.

    python3 scripts/sweep-audit.py            # all repos
    python3 scripts/sweep-audit.py ARC GRND   # named repos only

Exit code 0 = every repo clean, 1 = findings (printed with the repo name).
"""
import base64
import json
import re
import subprocess
import sys

OWNER = "iliFalk"
LABELS = 4          # the head carries four labelled bullets
MAX_LINES = 100     # a README is two screens, no more
MAX_CHARS = 5500
SHOT_WITHIN = 25    # the screenshot sits above this line
MAX_WORDS = 15      # the head sentence
# Implementation words that keep a stranger from starting; warnings only, the head may need one of them.
JARGON = ["framework", "backend", "frontend", "architecture", "pipeline", "api", "sdk", "docker",
          "container", "daemon", "middleware", "websocket", "seamless", "powerful", "flexible",
          "blazing", "next-generation", "streamable"]
SECRETS = [
    r"sk-or-v1-[A-Za-z0-9]{8,}", r"sk-[A-Za-z0-9]{20,}", r"AIza[A-Za-z0-9_\-]{20,}",
    r"ghp_[A-Za-z0-9]{20,}", r"gho_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}",
    r"xox[bp]-[A-Za-z0-9\-]{10,}", r"AKIA[0-9A-Z]{16}", r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
]
# Device-synced repositories: a README here lands in Ilja's vault as a note. Such a repo carries a
# description through gh api only. Never add a README to one of these.
EXEMPT = {"obsidian-vault", "obsidian-medical"}


def gh(*args):
    p = subprocess.run(["gh", "api", *args], capture_output=True, text=True)
    if p.returncode != 0:
        return None
    return p.stdout


def repos(argv):
    if argv:
        return argv
    p = subprocess.run(["gh", "repo", "list", OWNER, "--limit", "200", "--json", "name", "--jq", ".[].name"],
                       capture_output=True, text=True)
    return [n for n in p.stdout.splitlines() if n]


def plain(text):
    return re.sub(r"\s+", " ", re.sub(r"\*\*|`", "", text)).strip()


def is_decoration(line):
    """True for a line that carries no prose: badges, images, rules, HTML wrappers."""
    s = line.strip()
    if not s:
        return True
    if s.startswith(("<img", "<p ", "<p>", "</p>", "<!--")):
        return True
    if "![" in s:
        # A markdown image is a badge or a screenshot, never the head sentence.
        return True
    if re.fullmatch(r"(?:https?://\S+|\S+\.(?:svg|png|jpe?g|gif))", s):
        return True
    if re.fullmatch(r"[-*_=|\s]+", s):
        return True
    return False


def head(text):
    """Return (sentence, sentence_count, words, bullet_texts, block) of the head block."""
    lines = text.splitlines()
    try:
        start = next(i for i, l in enumerate(lines) if l.startswith("# "))
    except StopIteration:
        return "", 0, 0, [], ""
    block = []
    for ln in lines[start + 1:]:
        if ln.startswith("## "):
            break
        block.append(ln)
    bullet_texts = [ln.strip() for ln in block if ln.strip().startswith("- ")]
    para = []
    for ln in block:
        if ln.strip().startswith("- "):
            break
        if is_decoration(ln):
            if para and not ln.strip():
                break
            continue
        para.append(ln.strip())
    paragraph = plain(" ".join(para))
    cut = re.search(r"(?<=[.!?。！？])\s", paragraph)
    sentence = paragraph if not cut else paragraph[:cut.start() + 1]
    count = len(re.findall(r"[.!?。！？](?:\s|$)", paragraph)) or 1
    return sentence, count, len(sentence.rstrip(".").split()), bullet_texts, " ".join(block)



# Where a fact lives: `docs/` names are lower case, and the running side of a repo has its own files
# there, never beside the root README (Ilja, 2026-12-02).
# The root holds only what a platform knows; every other Markdown file belongs in docs/ (Ilja, 2026-12-02).
ROOT_ALLOWED = {
    "README.md", "LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE", "NOTICE", "NOTICE.md",
    "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md", "SUPPORT.md",
    "CODEOWNERS", "CITATION.cff", "AGENTS.md", "SPEC.md", "architecture.md",
    "goal-and-requirements.md",  # the spec graph keeps these two at the root
}


def naming(paths):
    """File-name findings: a root Markdown file the platform does not know, or a docs file in capitals."""
    findings = []
    for path in paths:
        base = path.rsplit("/", 1)[-1]
        if path.startswith("docs/") and base.lower().endswith(".md") and base != base.lower():
            findings.append(f"{path}: docs files are lower case — rename to {base.lower()}")
        if "/" not in path and base.lower().endswith((".md", ".markdown")) and base not in ROOT_ALLOWED:
            findings.append(f"{path}: the root holds only the platform's names — move it to docs/{base.lower()}")
    return findings

def check(name):
    meta = gh(f"repos/{OWNER}/{name}", "--jq", "{d:.description,b:.default_branch,a:.archived}")
    desc = (json.loads(meta).get("d") or "") if meta else ""
    # An archived repository is read-only: a naming finding there is a fact to report, not work to do
    # (Ilja, 2026-12-02 — the three archived repos keep their names on purpose).
    if meta and json.loads(meta).get("a") is True:
        return [], ["archived — read only, names left as they are"]
    raw = gh(f"repos/{OWNER}/{name}/readme", "--jq", ".content")
    if not raw or not raw.strip():
        return [f"no README on {json.loads(meta).get('b')}" if meta else "no README"]
    text = base64.b64decode(raw.strip().replace("\n", "")).decode("utf-8", "replace")
    sentence, count, words, bullets, block = head(text)
    findings = []
    warnings = []
    if not text.startswith("# "):
        findings.append("no H1")
    if count > 1:
        findings.append(f"head paragraph = {count} sentences")
    if words > MAX_WORDS:
        findings.append(f"head sentence = {words} words")
    if len(bullets) < LABELS:
        findings.append(f"{len(bullets)} labelled bullets, want {LABELS}")
    if bullets:
        entry = bullets[-1]
        if not re.search(r"`[^`]+`", entry) and not re.search(r"\]\([^)]+\)", entry):
            findings.append("the last bullet (how to start) carries neither a command nor a link")
    hits = sorted({w for w in JARGON if re.search(rf"\b{re.escape(w)}\b", block, re.I)})
    if hits:
        warnings.append("jargon in the head: " + ", ".join(hits))
    if plain(desc) != sentence:
        findings.append(f"description differs from the head sentence: {plain(desc)!r} != {sentence!r}")
    lines = text.splitlines()
    if len(lines) > MAX_LINES:
        findings.append(f"README is {len(lines)} lines, cap is {MAX_LINES}")
    if len(text) > MAX_CHARS:
        findings.append(f"README is {len(text)} characters, cap is {MAX_CHARS}")
    # A visual surface shows a picture; a config collection or a library shows
    # the artefact itself in a fenced block. Either must sit near the top.
    top = lines[:SHOT_WITHIN]
    has_picture = any(re.search(r"!\[[^\]]*\]\([^)]+\)|<img\s", line) for line in top)
    has_block = any(line.lstrip().startswith("```") for line in top)
    if not has_picture and not has_block:
        findings.append(f"no screenshot or code block in the first {SHOT_WITHIN} lines")

    # Strip the markdown furniture before reading a label: bullet lines arrive
    # as "- **Why:** ...", which a bare ^why match never sees.
    labels = [re.sub(r"^[\s\-**>]+|[*_]+", "", b).strip() for b in bullets]
    why = [b for b in labels if re.match(r"(why|warum|зачем)\b", b, re.I)]
    needs = [b for b in labels if re.match(r"(what it needs|was es braucht|что нужно)\b", b, re.I)]
    if why:
        findings.append("a 'Why' bullet is back: fold the reason into 'What it does', put 'What it needs' in its place")
    if needs == []:
        findings.append("no 'What it needs' bullet in the head")
    for pat in SECRETS:
        m = re.search(pat, text)
        if m:
            findings.append(f"credential shape at line {text[:m.start()].count(chr(10)) + 1}: {pat}")

    branch = json.loads(meta).get("b") if meta else "main"
    tree = gh(f"repos/{OWNER}/{name}/git/trees/{branch}?recursive=1", "--jq", ".tree[] | select(.type==\"blob\") | .path")
    paths = [line for line in tree.splitlines() if line.strip()] if tree else []
    findings += naming(paths)
    if re.search(r"(?m)^#{2,3}\s*(deploy|deployment|betrieb|deploying)\b", text, re.I):
        warnings.append("a deployment section sits in the README — it belongs in docs/deployment.md")
    return findings, warnings


def main(argv):
    bad = 0
    names = repos(argv)
    if not names:
        print("no repos resolved")
        return 1
    for name in names:
        if name in EXEMPT:
            print(f"skip {name} (device-synced: description only, no README)")
            continue
        found = check(name)
        findings, warnings = found if isinstance(found, tuple) else (found, [])
        for w in warnings:
            print(f"warn {name}: {w}")
        if findings:
            bad += 1
            print(f"FAIL {name}")
            for f in findings:
                print(f"       {f}")
        elif not warnings:
            print(f"ok   {name}")
    print(f"\n{len(names) - bad - len(EXEMPT & set(names))} checked, "
          f"{len(EXEMPT & set(names))} exempt, {bad} with findings")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
