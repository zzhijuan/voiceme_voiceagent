"""Verify every asset before any model load. No inference or network required."""
import json
import math
import os
from pathlib import Path
import sys
import zipfile
from unittest.mock import patch

from download_models import ROOT, MODELS, MANIFEST, SOURCES, verify, tagger_files

REPORT = ROOT / "reports/model_validation_report.json"
OV = "openvoice_v2/"
MELO = "melo_tts/"


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def config(path: Path) -> dict:
    cfg = json.loads(path.read_text())
    require(isinstance(cfg, dict) and bool(cfg), "empty or invalid JSON object")
    if path.name == "config.json":
        if path.parent.name == "bert":
            require(cfg["model_type"] == "bert" and cfg["hidden_size"] == 768, "wrong English BERT")
        else:
            data, model = cfg["data"], cfg["model"]
            require(data["sampling_rate"] > 0 and data["filter_length"] >= data["hop_length"] > 0
                    and math.prod(model["upsample_rates"]) == data["hop_length"], "invalid audio dimensions")
            if path.parent.name == "converter":
                require(cfg["_version_"] == "v2" and model["gin_channels"] > 0, "wrong converter")
            else:
                require(cfg["symbols"] and cfg["num_languages"] and cfg["num_tones"]
                        and cfg["train"]["segment_size"] % data["hop_length"] == 0, "invalid Melo dimensions")
                speakers = data["spk2id"]
                require(sorted(speakers.values()) == list(range(5)) and data["n_speakers"] >= 5,
                        "invalid speaker mapping")
    return cfg


def inspect_asset(spec: dict, entry: dict, base: Path) -> dict:
    """Use the independent source inventory even if the manifest was edited."""
    path = base / spec["path"]
    digest = verify(path, spec)
    require(all(entry.get(k) == v for k, v in spec.items()), "missing or altered manifest metadata")
    require(entry.get("local_sha256") == digest, "local SHA-256 mismatch")
    if path.suffix == ".json":
        config(path)
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            require(archive.testzip() is None, "corrupt archive")
        if path.name.endswith("_eng.zip"):
            for derived, data in tagger_files(path):
                require(derived.read_bytes() == data, f"invalid extracted file {derived.name}")
    return {"local_sha256": digest, "verified_against": next(iter(spec["upstream"])),
            "bytes": path.stat().st_size, "integrity": "passed"}


def compatibility() -> dict:
    """Construct the published CPU architectures without calling any forward method."""
    import torch
    import nltk
    import onnxruntime as ort
    from openvoice.api import OpenVoiceBaseClass
    from melo.models import SynthesizerTrn
    from wavmark.models.my_model import Model
    from transformers import BertForMaskedLM

    torch.set_num_threads(2)
    checks = {}

    def weights(name: str):
        return torch.load(MODELS / name, map_location="cpu", weights_only=True)

    def strict(name: str, model: torch.nn.Module, nested: bool = True) -> None:
        state = weights(name)
        model.cpu().eval().load_state_dict(state["model"] if nested else state, strict=True)
        checks[name] = "strict CPU state_dict match"

    ov = MODELS / OV / "converter/config.json"
    strict(OV + "converter/checkpoint.pth", OpenVoiceBaseClass(str(ov), device="cpu").model)
    strict(OV + "wavmark.model.pkl", Model(16000, 32, 1000, 400, 8), False)
    cfg = config(MODELS / MELO / "config.json")
    data = cfg["data"]
    strict(MELO + "checkpoint.pth", SynthesizerTrn(
        len(cfg["symbols"]), data["filter_length"] // 2 + 1,
        cfg["train"]["segment_size"] // data["hop_length"],
        n_speakers=data["n_speakers"], num_languages=cfg["num_languages"],
        num_tones=cfg["num_tones"], **cfg["model"]))
    channels = config(ov)["model"]["gin_channels"]
    for speaker in data["spk2id"]:
        name = OV + "base_speakers/ses/" + speaker.lower().replace("_", "-") + ".pth"
        tensor = weights(name)
        require(tensor.shape == (1, channels, 1) and tensor.is_floating_point()
                and torch.isfinite(tensor).all().item(), f"invalid speaker tensor {name}")
        checks[name] = list(tensor.shape)
    vad = OV + "silero_vad.onnx"
    session = ort.InferenceSession(str(MODELS / vad), providers=["CPUExecutionProvider"])
    require({"input", "state", "sr"} <= {i.name for i in session.get_inputs()}, "unexpected VAD inputs")
    checks[vad] = "CPU session loaded"
    with patch.object(nltk, "download", side_effect=RuntimeError("unexpected NLTK network request")):
        from melo.text import english, english_bert
        from nltk.tag import PerceptronTagger
        require(english.eng_dict and PerceptronTagger().classes, "missing dictionary or tagger")
        checks["English preprocessing"] = "offline G2P, CMU dictionary and JSON tagger loaded"
    bert, info = BertForMaskedLM.from_pretrained(
        MODELS / MELO / "bert", local_files_only=True, use_safetensors=True, output_loading_info=True)
    require(not info["missing_keys"] and not info["mismatched_keys"] and not info["error_msgs"]
            and len(english.tokenizer) == len(english_bert.tokenizer) == bert.config.vocab_size,
            f"BERT load mismatch {info}")
    checks[MELO + "bert/model.safetensors"] = {"status": "CPU loaded", "unused": info["unexpected_keys"]}
    return checks


def validate() -> dict:
    results = []
    report = {"files": results, "cpu": "skipped until all integrity checks pass", "passed": False}
    try:
        manifest = {x["path"]: x for x in json.loads(MANIFEST.read_text())}
    except (OSError, ValueError, TypeError, KeyError) as exc:
        report["manifest_error"] = str(exc)
        manifest = {}
    for spec in SOURCES:
        name = spec["path"]
        row = {"path": name}
        try:
            row.update(inspect_asset(spec, manifest.get(name, {}), MODELS))
        except Exception as exc:
            row.update(integrity="failed", error=str(exc), action="Run scripts/download_models.py and retry")
        results.append(row)
    if all(row["integrity"] == "passed" for row in results):
        try:
            report["cpu"] = compatibility()
            report["passed"] = True
        except Exception as exc:
            report["cpu"] = {"error": f"{type(exc).__name__}: {exc}",
                             "action": "Check source revisions and environment. Keep weights_only enabled."}
    return report


if __name__ == "__main__":
    os.environ.update(HF_HUB_OFFLINE="1", TORCH_FORCE_WEIGHTS_ONLY_LOAD="1")
    report = validate()
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print("PASS" if report["passed"] else "FAIL", REPORT)
    sys.exit(int(not report["passed"]))
