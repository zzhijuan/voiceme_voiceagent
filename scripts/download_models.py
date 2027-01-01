"""Fetch only pinned, public baseline resources. No tokens or model execution."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"
MANIFEST = MODELS / "model_manifest.json"
SOURCES = json.loads(Path(__file__).with_name("model_sources.json").read_text())


def verify(path: Path, spec: dict) -> str:
    """Compare to the pinned publisher digest independently of the local manifest."""
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"missing or non-regular file {path.name}")
    size = path.stat().st_size
    if not size or size != spec["size_bytes"]:
        raise ValueError(f"size {size}, expected {spec['size_bytes']} bytes")
    local = hashlib.sha256()
    git = hashlib.sha1(f"blob {size}\0".encode())
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            local.update(chunk)
            if "git_blob_sha1" in spec["upstream"]:
                git.update(chunk)
    for kind, digest in spec["upstream"].items():
        if {"sha256": local, "git_blob_sha1": git}[kind].hexdigest() != digest:
            raise ValueError(f"upstream {kind} mismatch")
    if not spec["upstream"]:
        raise ValueError("no trusted upstream digest")
    return local.hexdigest()


def acquire(spec: dict, previous: dict) -> dict:
    path = MODELS / spec["path"]
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        digest = verify(path, spec)
        print("Verified existing", spec["path"], flush=True)
        date = previous.get("downloaded_utc") if digest == previous.get("local_sha256") else None
    except ValueError:
        print("Downloading", spec["path"], flush=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            partial = Path(tmp.name)
        try:
            subprocess.run(["curl", "-q", "--proto", "=https", "-fsSL", "--retry", "3",
                            "--connect-timeout", "20", "--max-time", "1200", "-o", str(partial),
                            spec["source_url"]], check=True)
            digest = verify(partial, spec)
            partial.replace(path)
            date = datetime.now(timezone.utc).isoformat()
        finally:
            partial.unlink(missing_ok=True)
    return dict(spec, local_sha256=digest, downloaded_utc=date)


def tagger_files(archive: Path):
    """NLTK opens its modern JSON tagger as regular files. Never extract pickle."""
    with zipfile.ZipFile(archive) as z:
        for key in ("weights", "classes", "tagdict"):
            name = f"{archive.stem}/{archive.stem}.{key}.json"
            yield archive.parent / name, z.read(name)


def main() -> int:
    MODELS.mkdir(exist_ok=True)
    previous = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else []
    known = {x["path"]: x for x in previous}
    results = []
    for spec in SOURCES:
        try:
            item = acquire(spec, known.get(spec["path"], {}))
            if spec["path"].endswith("_eng.zip"):
                for path, data in tagger_files(MODELS / spec["path"]):
                    path.parent.mkdir(exist_ok=True)
                    if not path.exists() or path.read_bytes() != data:
                        path.write_bytes(data)
            results.append(item)
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            print(f"{spec['path']}: {exc}. Check source and connectivity, then retry.", file=sys.stderr)
    temp = MANIFEST.with_suffix(".tmp")
    temp.write_text(json.dumps(results, indent=2) + "\n")
    temp.replace(MANIFEST)
    print(f"{len(results)}/{len(SOURCES)} verified, {sum(x['size_bytes'] for x in results)} bytes")
    return int(len(results) != len(SOURCES))


if __name__ == "__main__":
    sys.exit(main())
