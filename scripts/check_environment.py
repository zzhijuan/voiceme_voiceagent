"""Offline import and native CPU smoke checks. Never process audio."""
import importlib
import importlib.metadata as metadata
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    if Path(sys.prefix) != ROOT / ".local/env":
        sys.exit("Activate the project environment or run .local/env/bin/python scripts/check_environment.py")
    os.environ.update(HF_HUB_OFFLINE="1", TORCH_FORCE_WEIGHTS_ONLY_LOAD="1")
    os.environ["PATH"] = f"{sys.prefix}/bin" + os.pathsep + os.environ["PATH"]
    print(platform.platform(), sys.version.split()[0])
    subprocess.run([sys.executable, "-m", "pip", "check"], check=True)
    for line in (ROOT / "requirements.lock").read_text().splitlines():
        package, expected = line.split("==")
        if metadata.version(package) != expected:
            raise ValueError(f"{package} must be {expected}")
    for tool in ("ffmpeg", "ffprobe"):
        subprocess.run([str(Path(sys.prefix) / "bin" / tool), "-version"],
                       stdout=subprocess.DEVNULL, check=True)
    for name in ("torch", "torchaudio", "numpy", "librosa", "soundfile", "numba",
                 "transformers", "onnxruntime", "whisper", "whisper_timestamped",
                 "faster_whisper", "wavmark", "openvoice.se_extractor", "openvoice.api", "melo.api"):
        module = importlib.import_module(name)
        print(name, getattr(module, "__version__", "OK"))
    import torch
    from openvoice import se_extractor as se
    from melo.api import TTS
    from openvoice.api import ToneColorConverter
    for obj in (se.get_se, se.get_audio_tensor, se.get_vad_segments, se.WhisperModel,
                se.split_audio_vad, se.split_audio_whisper, TTS, ToneColorConverter):
        if not callable(obj):
            raise TypeError(f"Missing baseline function {obj}")
    x = torch.ones((2, 2), device="cpu")
    if (x @ x).sum().item() != 8:
        raise RuntimeError("CPU matrix product failed")
    print("CPU and baseline imports passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"Environment check failed ({type(exc).__name__}): {exc}. Re-run scripts/setup_environment.py.")
