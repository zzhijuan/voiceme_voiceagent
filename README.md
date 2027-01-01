# VoiceMe local voice setup

Phase 1 covers environment, English model acquisition and offline compatibility checks.
Run from this directory on macOS arm64 with Git, curl and Python 3.9+ available.
No admin install or shell initialization is required.

```sh
/usr/bin/python3 scripts/setup_environment.py
source .local/forge/etc/profile.d/conda.sh
conda activate "$PWD/.local/env"
python scripts/check_environment.py
```

The bootstrap verifies Miniforge 26.11.0-0, uses the explicit conda-forge
package lock (including FFmpeg and libsndfile), installs requirements.lock,
and checks out pinned upstream code into the ignored .local directory.
environment.yml describes the same environment at the top level.
Use the bootstrap to install the source trees and their Python paths too.
Run it again after moving the project or changing dependencies. Use
`conda deactivate` when done. The shell activation is optional if invoking
`.local/env/bin/python` directly.

## CPU baseline

Python 3.11.18, torch and torchaudio 2.8.0, NumPy 1.26.4, librosa 0.9.1,
Numba 0.63.1 and llvmlite 0.46.0. The older llvmlite 0.44 build failed
against the Conda C++ runtime. Setuptools stays at 80.9.0 for pkg_resources.
The older upstream NumPy 1.22 predates Python 3.11 wheels. Faster-whisper
1.1.1 and Transformers 4.48.3 share a modern tokenizers dependency in
place of the upstream 0.9.0 and 4.27.4 pair. See requirements.lock for
the full tested set.

OpenVoice imports faster-whisper and whisper-timestamped 1.14.2 eagerly.
Both remain installed with openai-whisper 20250625. get_se(vad=True) uses
Silero. The alternative split_audio_whisper hardcodes CUDA FP16 and a medium
ASR model. That path cannot run unchanged here. No standalone transcription
or ASR weights are needed for the default VAD path.

The original source checkouts stay intact. A generated English copy of Melo
defers the cleaner import, routes get_bert to English only, reuses the exact
distribute_phone helper without loading the Japanese tokenizer, reads CMU
text instead of a pickle, uses a local BERT path and respects explicit CPU
selection. This avoids network side effects on import. No other language is
supported by that copy. gruut and language packs serve French/Spanish
phonemizers, Gradio serves the demo apps, TensorBoard serves training, and
the openai API client and python-dotenv have no imports in the baseline
modules. These are omitted. The standalone apps and training are untested.

Japanese and Korean initialization normally imports MeCab, UniDic,
pykakasi, fugashi, num2words, g2pkk, anyascii and jamo. These are absent
from the final lock. The English g2p code uses inflect and g2p_en.
OpenVoice imports its Mandarin cleaners even for English, so jieba,
pypinyin and cn2an remain. langid belongs to the demo, loguru to dataset
utilities and Melo defines txtsplit locally in split_utils.py. To verify
the reduced set, run both the offline validation and CPU constructor test
below. They do not establish speech quality or end-to-end inference.

## Download, verify and test

Run in the activated environment from the project root.

```sh
python scripts/download_models.py
python scripts/validate_model_files.py
VOICEME_CPU_TEST=1 python -m unittest discover -s tests -v
```

The downloader uses HTTPS curl and no credentials. Its source of truth is
scripts/model_sources.json, reviewed separately from the generated manifest.
Hugging Face LFS SHA-256 values come from the model API with blobs=true.
For regular Git files, verify the Git object ID including the blob header.
The NLTK index provides SHA-256. Local SHA-256 alone proves no provenance.
Only trust a reviewed checkout of the scripts, lock files and source inventory.
The upstream metadata is not independently signed. Do not bypass mismatches.
Rerun the downloader for missing or damaged files. If an existing file is
valid but its original date is unknown, the timestamp remains null.

- models/openvoice_v2 contains converter, base_speakers/ses, WavMark and Silero.
- models/melo_tts contains the English config and checkpoint, bert, CMUdict
  text and nltk_data. g2p_en checks for the older tagger zip on import.
  Keep it archived. Only the modern JSON tagger is expanded and loaded.
- models/model_manifest.json records downloads. reports/model_validation_report.json
  records offline results. [Third-party notices](THIRD_PARTY_NOTICES.md)
  describe rights and open questions. Both model folders and .local are ignored.

Integrity failures prevent CPU loading. The validator uses restricted
PyTorch loads, BERT safetensors, and a CPU session for the published Silero
ONNX asset. No model is converted. The optional integration test only
redirects WavMark's download lookup to verified local bytes and forces
restricted loading. It never calls synthesis, conversion or segmentation.
Phase 2 will need explicit offline resource routing for WavMark and the
Silero Torch Hub loader before running the default pipeline with user data.
