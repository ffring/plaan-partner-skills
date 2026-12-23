"""Copy only the distributed kit into a fresh, self-contained directory."""
import argparse
import hashlib
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("destination", type=Path)
dst = parser.parse_args().destination.expanduser()
manifest = root / "MANIFEST.sha256"
files = {}
for line in manifest.read_text(encoding="utf8").splitlines():
    sha, name = line.split("  ", 1)
    rel = Path(name)
    if rel.is_absolute() or ".." in rel.parts or (root / rel).resolve() != root / rel:
        raise SystemExit("Проверь путь в комплекте")
    content = (root / rel).read_bytes().replace(b"\r\n", b"\n") if rel.suffix in (".md", ".py", ".mjs", ".json") else (root / rel).read_bytes()
    if hashlib.sha256(content).hexdigest() != sha:
        raise SystemExit("Файл изменён. Возьми чистую копию комплекта. " + name)
    files[rel] = content
if dst.exists():
    raise SystemExit("Используй новую папку. Существующие файлы сохранятся.")
dst.mkdir(parents=True)
for rel, content in files.items():
    dest = dst / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(content)
(dst / manifest.name).write_bytes(manifest.read_bytes())
print("Готово. Открой папку с агентом и передай задание из кабинета.")
