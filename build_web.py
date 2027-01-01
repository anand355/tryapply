"""Compile only the frontend into the directory served by app.py."""
import os
from pathlib import Path
import shutil
import subprocess

root = Path(__file__).resolve().parent
public_env = {k:v for k,v in os.environ.items() if k != "TRYNAPPLY_DATABASE_URL"}
npm = "npm.cmd" if os.name == "nt" else "npm"
for command in (["ci", "--include=dev", "--no-audit", "--no-fund"], ["run","build"]):
    subprocess.run([npm, *command], cwd=root/"frontend", env=public_env, check=True)
source = root/"frontend/dist"
if not (source/"index.html").is_file():
    raise SystemExit("Missing Vite index.")
if any(p.is_symlink() or p.name.startswith(".env") or p.suffix.lower() in {".sql",".pem",".key",".py",".map"}
       for p in source.rglob("*")):
    raise SystemExit("Unexpected file in frontend/dist. Check frontend/public.")
output = root/"web_bundle"
if output.exists():
    raise SystemExit("Expected a clean build directory. Remove only the generated web_bundle directory before rebuilding.")
shutil.copytree(source,output)
