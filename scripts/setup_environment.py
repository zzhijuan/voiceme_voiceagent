"""Bootstrap the isolated Apple Silicon environment from pinned sources."""
import ast
import hashlib
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
PREFIX = LOCAL / "env"
PYTHON = PREFIX / "bin/python"
FORGE = LOCAL / "forge"
VERSION = "26.11.0-0"
DIGEST = "f509ae502e54439ac040dc2bd16fe4fb6e94fcc69d268bc3ed4043e055bbcf73"
REPOS = {"OpenVoice": "74a1d147b17a8c3092dd5430504bd83ef6c7eb23",
         "MeloTTS": "209145371cff8fc3bd60d7be902ea69cbdb7965a"}


def run(*args: object) -> None:
    subprocess.run(list(map(str, args)), check=True, cwd=ROOT)


def install_sources() -> None:
    """Use unmodified Git checkouts plus an English-only import overlay."""
    for name, rev in REPOS.items():
        repo = LOCAL / name
        if not repo.exists():
            run("git", "init", "-q", repo)
            run("git", "-C", repo, "fetch", "--depth=1",
                f"https://github.com/myshell-ai/{name}.git", rev)
            run("git", "-C", repo, "checkout", "--detach", rev)
        if subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"]).decode().strip() != rev:
            raise SystemExit(f"Unexpected {name} revision. Move {repo} aside and retry.")
        run("git", "-C", repo, "diff", "--exit-code", "HEAD")
    import shutil
    source = LOCAL / "MeloTTS/melo"
    overlay = LOCAL / "english/melo"
    shutil.copytree(source, overlay, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("*.pickle", "__pycache__"))
    folder = overlay / "text"
    cleaner = folder / "cleaner.py"
    text = cleaner.read_text()
    text = "import copy\nfrom . import cleaned_text_to_sequence\n" + text[text.index("def clean_text("):]
    text = text.replace("language_module = language_module_map[language]",
                        'if language != "EN": raise ValueError("English only")\n    from . import english as language_module')
    cleaner.write_text(text)
    init = folder / "__init__.py"
    init.write_text(init.read_text().split("    from .chinese_bert")[0] +
                    '    if language != "EN": raise ValueError("English only")\n'
                    '    from .english_bert import get_bert_feature\n'
                    '    return get_bert_feature(norm_text, word2ph, device)\n')
    # Reuse the exact pure helper without initializing Japanese NLP resources.
    jp = (folder / "japanese.py").read_text()
    helper = next(ast.get_source_segment(jp, node) for node in ast.parse(jp).body
                  if getattr(node, "name", "") == "distribute_phone")
    for name in ("english.py", "english_bert.py"):
        path = folder / name
        text = path.read_text().replace("from .japanese import distribute_phone", helper)
        text = text.replace("'bert-base-uncased'", repr(str(ROOT / "models/melo_tts/bert")))
        if name == "english.py":
            nltk_path = repr(str(ROOT / "models/melo_tts/nltk_data"))
            text = text.replace("from g2p_en import G2p", f"import nltk\nnltk.data.path[:] = [{nltk_path}]\nfrom g2p_en import G2p")
            text = text.split("def cache_dict")[0] + "eng_dict = read_dict()\n\n" + text[text.index("def refine_ph"):]
            text = text.replace('os.path.join(current_file_path, "cmudict.rep")',
                                repr(str(ROOT / "models/melo_tts/cmudict.rep")))
        else:
            text = text[:text.index("    if (")] + text[text.index("    if not device:"):]
        path.write_text(text)
    site = PREFIX / "lib/python3.11/site-packages"
    (site / "voiceme.pth").write_text(f"{LOCAL}/OpenVoice\n{LOCAL}/english\n")


def main() -> None:
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"):
        sys.exit("This native lock targets macOS arm64. Resolve native packages for your platform first.")
    (LOCAL / "home").mkdir(parents=True, exist_ok=True)
    os.environ.update(HOME=str(LOCAL / "home"), CONDA_PKGS_DIRS=str(LOCAL / "pkgs"),
                      CONDA_ENVS_PATH=str(LOCAL / "envs"), PIP_CACHE_DIR=str(LOCAL / "pip"),
                      PYTHONNOUSERSITE="1")
    conda = FORGE / "bin/conda"
    if not conda.exists():
        installer = LOCAL / "forge.sh"
        url = f"https://github.com/conda-forge/miniforge/releases/download/{VERSION}/Miniforge3-{VERSION}-MacOSX-arm64.sh"
        run("curl", "-fsSL", "--retry", 3, url, "-o", installer)
        if hashlib.sha256(installer.read_bytes()).hexdigest() != DIGEST:
            sys.exit("Miniforge SHA-256 mismatch. Check upstream before retrying.")
        run("bash", installer, "-b", "-p", FORGE)
    if not PYTHON.exists():
        run(conda, "create", "-y", "-p", PREFIX, "--file", "conda-osx-arm64.lock")
    run(PYTHON, "-m", "pip", "install", "-r", "requirements.lock")
    install_sources()
    run(PYTHON, "scripts/check_environment.py")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Setup failed. Check the command above, disk space and network, then retry. {exc}")
