"""Adds model(s) to the library in the right folder and pushes. See AI_GUIDE.txt.

  python tools/add_model.py "C:\\path\\Model.fbx" --game "Game Name" [--name Model_Name] [--thumb pic.jpg] [--no-push]
  python tools/add_model.py --list-games
"""
import argparse, re, shutil, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
models_dir = root / "models"


def clean(s):
    s = re.sub(r"[^A-Za-z0-9_]+", "_", s.strip())
    return re.sub(r"_+", "_", s).strip("_") or "Model"


def game_folder(game):
    want = clean(game)
    models_dir.mkdir(exist_ok=True)
    for d in models_dir.iterdir():  # reuse an existing folder that matches ignoring case/underscores
        if d.is_dir() and d.name.lower().replace("_", "") == want.lower().replace("_", ""):
            return d
    return models_dir / want


def git(*a, check=True):
    r = subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    if check and r.returncode:
        sys.exit("git " + " ".join(a) + " failed:\n" + (r.stdout + r.stderr).strip())
    return r


ap = argparse.ArgumentParser()
ap.add_argument("fbx", nargs="*")
ap.add_argument("--game")
ap.add_argument("--name")
ap.add_argument("--thumb")
ap.add_argument("--no-push", action="store_true")
ap.add_argument("--list-games", action="store_true")
a = ap.parse_args()

if a.list_games:
    for d in sorted(models_dir.iterdir()) if models_dir.is_dir() else []:
        if d.is_dir():
            print(f"{d.name}  ({sum(1 for m in d.iterdir() if m.is_dir())} models)")
    sys.exit(0)
if not a.fbx or not a.game:
    sys.exit("Need at least one .fbx path and --game \"Game Name\". See --list-games for existing games.")
if a.name and len(a.fbx) > 1:
    sys.exit("--name only works with one .fbx.")

if (root / ".git").exists():
    git("pull", "--rebase", "--autostash", check=False)

added = []
gdir = game_folder(a.game)
for p in a.fbx:
    src = Path(p)
    if not src.is_file() or src.suffix.lower() != ".fbx":
        sys.exit(f"Not an .fbx file: {p}")
    name = clean(a.name or src.stem)
    dest = gdir / name
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest / f"{name}.fbx")
    d = src.parent
    fbm = d / f"{src.stem}.fbm"
    tex = d / "textures"
    if fbm.is_dir():
        shutil.copytree(fbm, dest / "textures", dirs_exist_ok=True)
    elif tex.is_dir():
        own = d.name == src.stem
        (dest / "textures").mkdir(exist_ok=True)
        for t in tex.iterdir():
            if t.is_file() and (own or t.name.lower().startswith(src.stem.lower())):
                shutil.copy2(t, dest / "textures" / t.name)
        if not any((dest / "textures").iterdir()):
            (dest / "textures").rmdir()
    if a.thumb and len(a.fbx) == 1:
        ext = Path(a.thumb).suffix.lower().lstrip(".") or "jpg"
        shutil.copy2(a.thumb, dest / f"thumb.{'jpg' if ext == 'jpeg' else ext}")
    added.append(f"{gdir.name}/{name}")
    print("Added", f"{gdir.name}/{name}")

if (root / ".git").exists() and not a.no_push:
    git("add", "-A")
    git("commit", "-m", "Add " + ", ".join(added))
    r = git("push", check=False)
    if r.returncode:
        git("pull", "--rebase", "--autostash", check=False)
        r = git("push", check=False)
    print("Pushed. The site updates in about a minute." if not r.returncode else "Push failed (no write access?):\n" + r.stderr.strip())
else:
    print("Done (not pushed).")
