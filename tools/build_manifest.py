"""Scans models/<Game>/<Name>/ and writes data/models.json (the list the site shows). Runs on every push.
Also writes AI_GUIDE.txt from AI_GUIDE.template.txt with this site's real address filled in."""
import json, os, re
from pathlib import Path

root = Path(__file__).resolve().parent.parent
models_dir = root / "models"
THUMBS = ("thumb.jpg", "thumb.jpeg", "thumb.png", "thumb.webp")
SKIP = set(THUMBS) | {"meta.json"}

models, warn = [], []
if models_dir.is_dir():
    for gdir in sorted(p for p in models_dir.iterdir() if p.is_dir()):
        group = gdir.name.replace("_", " ")
        for mdir in sorted(p for p in gdir.iterdir() if p.is_dir()):
            files = [p for p in sorted(mdir.rglob("*")) if p.is_file() and not (p.parent == mdir and p.name.lower() in SKIP)]
            if not any(f.suffix.lower() == ".fbx" for f in files):
                warn.append(f"{gdir.name}/{mdir.name}: no .fbx inside, skipped")
                continue
            thumb = next((f"models/{gdir.name}/{mdir.name}/{t}" for t in THUMBS if (mdir / t).exists()), None)
            tris = 0
            mf = mdir / "meta.json"
            if mf.exists():
                try:
                    tris = int(json.loads(mf.read_text(encoding="utf-8-sig")).get("tris", 0))
                except Exception:
                    pass
            for f in files:
                if f.stat().st_size > 95 * 1048576:
                    warn.append(f"{f.relative_to(root).as_posix()} is over GitHub's 100 MB file limit")
            models.append({
                "id": f"{gdir.name}/{mdir.name}", "name": mdir.name, "group": group, "tris": tris,
                "bytes": sum(f.stat().st_size for f in files), "thumb": thumb,
                "files": [{"path": f"models/{gdir.name}/{mdir.name}/{f.relative_to(mdir).as_posix()}", "rel": f.relative_to(mdir).as_posix()} for f in files],
            })

models.sort(key=lambda m: (m["group"].lower(), m["name"].lower()))
(root / "data").mkdir(exist_ok=True)
(root / "data" / "models.json").write_text(json.dumps({"models": models}, separators=(",", ":")), encoding="utf-8")

repo = os.environ.get("GITHUB_REPOSITORY", "YOURNAME/modelhub")
owner, name = repo.split("/", 1)
tpl = root / "AI_GUIDE.template.txt"
if tpl.exists():
    (root / "AI_GUIDE.txt").write_text(
        tpl.read_text(encoding="utf-8").replace("{{SITE}}", f"https://{owner}.github.io/{name}/").replace("{{REPO}}", f"https://github.com/{repo}"),
        encoding="utf-8")

mb = sum(m["bytes"] for m in models) / 1048576
print(f"{len(models)} models in {len(set(m['group'] for m in models))} games, {mb:.0f} MB")
for w in warn:
    print("WARNING:", w)
if mb > 900:
    print("WARNING: site is over ~900 MB; GitHub Pages stops at 1 GB.")
