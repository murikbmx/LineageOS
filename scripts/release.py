#!/usr/bin/env python3
"""Publish a new LineageOS build: GitHub release + builds.json + changelog.

    scripts/release.py 20261215                 # what would happen (nothing changes)
    scripts/release.py 20261215 --apply         # do it and push
    scripts/release.py 20261215 --apply --devices nabu
    scripts/release.py 20261215 --apply --kernel shiba=/path/zum-...zip --kernel nabu=/path/nabu-...zip
    scripts/release.py --changelog-only --apply # only regenerate changelog.json and push

For each device it takes from the LOS tree:
  out/dist_signed/<dev>/lineage-<ver>-<date>-<dev>-signed.zip   (OTA zip)
  Image/<dev>/*.img                                              (fastboot images)
then uploads them to the release <date>, puts a new build at the top of
rom.builds in builds.json (the changelog is the commits since the previous
build for that device, from changelog.json) and regenerates changelog.json.
Edit the changelog lines in builds.json afterwards if you want them in Russian.
"""
import argparse, datetime, hashlib, json, os, re, subprocess, sys, tempfile, zipfile
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
REPO = "murikbmx/LineageOS"


def sh(*cmd, **kw):
    return subprocess.run(cmd, check=True, text=True, **kw)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def size(path):
    n = os.path.getsize(path)
    return f"{n / 2**30:.2f} ГиБ".replace(".", ",") if n >= 2**30 else f"{round(n / 2**20)} МиБ"


def regen_changelog(tree):
    out = subprocess.run([sys.executable, str(SITE / "scripts/gen-changelog.py"), str(tree)],
                         check=True, capture_output=True, text=True).stdout
    (SITE / "changelog.json").write_text(out)
    return json.loads(out)


def commits_since(changelog, dev, since):
    """Subjects of commits for this device newer than the date of the previous build."""
    lines = []
    for p in changelog["projects"]:
        if p["device"] not in ("all", dev):
            continue
        for c in p["commits"]:
            if c["date"] > since and not c["subject"].startswith("Revert"):
                lines.append((c["date"], c["subject"]))
    return [s for _, s in sorted(lines, reverse=True)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("date", nargs="?", help="build date, as in the zip name (YYYYMMDD)")
    ap.add_argument("--tree", default="/mnt/android/los24")
    ap.add_argument("--version", default="24.0", help="LineageOS version in the zip name")
    ap.add_argument("--devices", default="shiba,nabu")
    ap.add_argument("--kernel", action="append", default=[], metavar="DEV=ZIP",
                    help="also publish an AnyKernel3 zip as the device's newest kernel build")
    ap.add_argument("--changelog-only", action="store_true")
    ap.add_argument("--apply", action="store_true", help="without it nothing is uploaded or written")
    a = ap.parse_args()
    tree = Path(a.tree)

    if a.changelog_only:
        if a.apply:
            regen_changelog(tree)
            commit_push(["changelog.json"], "Update changelog")
        else:
            print("would regenerate changelog.json from", tree)
        return

    if not a.date or not re.fullmatch(r"\d{8}", a.date):
        ap.error("give the build date as YYYYMMDD")
    iso = datetime.datetime.strptime(a.date, "%Y%m%d").date().isoformat()
    devices = a.devices.split(",")
    kernels = dict(k.split("=", 1) for k in a.kernel)
    url = f"https://github.com/{REPO}/releases/download/{a.date}/"

    # Collect files
    assets, plan = [], {}
    tmp = Path(tempfile.mkdtemp())
    for dev in devices:
        rom = tree / f"out/dist_signed/{dev}/lineage-{a.version}-{a.date}-{dev}-signed.zip"
        if not rom.exists():
            sys.exit(f"нет {rom}")
        imgs = sorted((tree / f"Image/{dev}").glob("*.img"))
        if not imgs:
            sys.exit(f"нет образов в {tree}/Image/{dev}")
        fb = tmp / f"{dev}-fastboot-images-{a.date}.zip"
        with zipfile.ZipFile(fb, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for i in imgs:
                z.write(i, i.name)
        plan[dev] = {"rom": rom, "fb": fb, "imgs": [i.stem for i in imgs], "kernel": kernels.get(dev)}
        assets += [rom, fb] + ([Path(kernels[dev])] if dev in kernels else [])

    print(f"Релиз {a.date} в {REPO}:")
    for f in assets:
        print(f"  {f.name}  {size(f)}")
    if not a.apply:
        print("\nЭто проверка. Добавь --apply, чтобы загрузить, обновить сайт и запушить.")
        return

    # Changelog first: the per-build lists come from it
    data = json.loads((SITE / "builds.json").read_text())
    changelog = regen_changelog(tree)

    for dev in devices:
        d = next(x for x in data["devices"] if x["id"] == dev)
        p = plan[dev]
        prev = d["rom"]["builds"][0]["date"] if d["rom"]["builds"] else "0000-00-00"
        new = commits_since(changelog, dev, prev) or ["Обновление из upstream LineageOS"]
        build = {
            "version": p["rom"].stem, "date": iso, "size": size(p["rom"]), "type": "user · подписано",
            "url": url + p["rom"].name, "sha256": sha256(p["rom"]),
            "extra": [{"title": "Образы для fastboot", "desc": ", ".join(p["imgs"]), "size": size(p["fb"]),
                       "url": url + p["fb"].name, "sha256": sha256(p["fb"])}],
            "changelog": new[:15] + ([f"…и ещё {len(new) - 15}, полный список в ченжлоге"] if len(new) > 15 else []),
        }
        d["rom"]["builds"].insert(0, build)
        if p["kernel"]:
            k = Path(p["kernel"])
            d["kernel"]["builds"].insert(0, {
                "version": k.stem.rsplit("_", 1)[0], "date": iso, "size": size(k), "type": f"AnyKernel3 · {dev}",
                "url": url + k.name, "sha256": sha256(k), "changelog": []})
        # keep file names in the install guide current
        d["install"]["steps"] = [re.sub(r"\d{8}", a.date, s) if f"-{dev}" in s or f"{dev}-" in s else s
                                 for s in d["install"]["steps"]]

    (SITE / "builds.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")

    notes = [f"LineageOS {a.version}, сборка {iso}. Неофициальные сборки от murikbmx и Claude.",
             f"Сайт с инструкциями: https://murikbmx.github.io/LineageOS/ · "
             f"[полный ченжлог](https://murikbmx.github.io/LineageOS/changelog.html)", "",
             "| Файл | SHA-256 |", "|---|---|"]
    notes += [f"| `{f.name}` | `{sha256(f)}` |" for f in assets]
    for dev in devices:
        d = next(x for x in data["devices"] if x["id"] == dev)
        notes += ["", f"### {d['name']} ({dev})"] + [f"- {c}" for c in d["rom"]["builds"][0]["changelog"]]
    nf = tmp / "notes.md"
    nf.write_text("\n".join(notes) + "\n")

    sh("gh", "release", "create", a.date, "-R", REPO, "--target", "main",
       "--title", f"LineageOS {a.version} — {iso}", "--notes-file", str(nf), *map(str, assets))
    commit_push(["builds.json", "changelog.json"], f"Add the {iso} builds")
    print("Готово:", f"https://github.com/{REPO}/releases/tag/{a.date}")


def commit_push(files, msg):
    sh("git", "-C", str(SITE), "add", *files)
    if subprocess.run(["git", "-C", str(SITE), "diff", "--cached", "--quiet"]).returncode == 0:
        print("Изменений нет")
        return
    sh("git", "-C", str(SITE), "commit", "-q", "-m",
       f"{msg}\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>")
    sh("git", "-C", str(SITE), "push", "-q")


if __name__ == "__main__":
    main()
