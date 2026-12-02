#!/usr/bin/env python3
"""Generate changelog.json from murikbmx's commits in the forked projects of a
LineageOS tree.

Usage: scripts/gen-changelog.py [/mnt/android/los24] > changelog.json
"""
import json, re, subprocess, sys
from pathlib import Path

TREE = Path(sys.argv[1] if len(sys.argv) > 1 else "/mnt/android/los24")
AUTHOR = "murikbmx"
NOISE = re.compile(r"^(Remove \.github|Add auto-sync with upstream workflow)$")
SHIBA = ("device/google/", "vendor/google/")
NABU = ("device/xiaomi/nabu", "kernel/xiaomi/nabu", "vendor/xiaomi/nabu")

def projects():
    seen = {}
    for f in [TREE / ".repo/manifests/default.xml", *sorted((TREE / ".repo/manifests/snippets").glob("*.xml"))]:
        for m in re.finditer(r"<project\b[^>]*>", f.read_text()):
            tag = m.group(0)
            name = re.search(r'name="([^"]+)"', tag)
            path = re.search(r'path="([^"]+)"', tag)
            if name and name.group(1).startswith(AUTHOR + "/"):
                seen[(path or name).group(1)] = name.group(1)
    return seen

def device_of(path):
    if path.startswith(NABU): return "nabu"
    if path.startswith(SHIBA): return "shiba"
    return "all"

out = []
for path, repo in sorted(projects().items()):
    if path == "android" or not (TREE / path / ".git").exists():
        continue
    log = subprocess.run(
        ["git", "-C", str(TREE / path), "log", "--no-merges", f"--author={AUTHOR}",
         "--date=short", "--format=%H%x1f%ad%x1f%s%x1f%(trailers:key=Co-Authored-By,valueonly,separator=;)%x1e", "HEAD"],
        capture_output=True, text=True).stdout
    commits = []
    for rec in filter(None, (r.strip("\n") for r in log.split("\x1e"))):
        sha, date, subj, co = (rec.split("\x1f") + [""])[:4]
        subj = re.sub(r"\s+(Signed-off-by|Change-Id):.*$", "", subj)
        if NOISE.match(subj):
            continue
        commits.append({"sha": sha[:12], "date": date, "subject": subj,
                        "claude": "anthropic.com" in co})
    if commits:
        out.append({"path": path, "repo": repo, "device": device_of(path),
                    "url": f"https://github.com/{repo}", "commits": commits})

out.sort(key=lambda p: max(c["date"] for c in p["commits"]), reverse=True)
json.dump({"tree": "LineageOS 24.0 (gmscompat)", "author": AUTHOR, "projects": out},
          sys.stdout, ensure_ascii=False, indent=1)
print()
