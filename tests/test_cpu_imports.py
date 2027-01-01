"""Optional integration check with local verified artifacts only."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from download_models import MODELS, SOURCES, verify


@unittest.skipUnless(os.environ.get("VOICEME_CPU_TEST") == "1", "requires the full environment and models")
class CpuApiTests(unittest.TestCase):
    def test_api_constructors(self) -> None:
        for spec in SOURCES:
            verify(MODELS / spec["path"], spec)
        with patch.dict(os.environ, HF_HUB_OFFLINE="1", TORCH_FORCE_WEIGHTS_ONLY_LOAD="1"):
            import torch
            import wavmark
            from openvoice.api import ToneColorConverter
            from melo.api import TTS
            torch.set_num_threads(2)
            # Resolve the default WavMark request to the verified local file.
            ov = MODELS / "openvoice_v2"
            with patch.object(wavmark, "hf_hub_download", return_value=str(ov / "wavmark.model.pkl")) as hub:
                converter = ToneColorConverter(str(ov / "converter/config.json"), device="cpu")
                hub.assert_called_once()
                self.assertEqual(hub.call_args.kwargs["repo_id"], "M4869/WavMark")
                self.assertIn(hub.call_args.kwargs["filename"], next(
                    s["source_url"] for s in SOURCES if s["path"].endswith(".pkl")))
            converter.load_ckpt(str(ov / "converter/checkpoint.pth"))
            melo = MODELS / "melo_tts"
            speaker = TTS(language="EN", device="cpu", config_path=str(melo / "config.json"),
                          ckpt_path=str(melo / "checkpoint.pth"))
            for model in (speaker.model, converter.model, converter.watermark_model):
                self.assertTrue(all(p.device.type == "cpu" for p in model.parameters()))
