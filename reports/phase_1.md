# VoiceMe Phase 1 completion report

Local run on December 31, 2026, Chicago time. UTC timestamps fall on January 1, 2027.
The starting folder was empty, with no Git metadata. The supplied remote
advertised no refs. No commits, pushes or application changes were made.

| Task ID | Status | Deliverables | Test results | Remaining issues |
|---|---|---|---|---|
| 1.1 | Passed locally | environment.yml, native and pip locks, setup and check scripts, README | Repeated setup, pip check, baseline imports, CPU matrix product and native tools passed | Only macOS arm64 tested. Clean lock replay was dry-run for Conda. |
| 1.3 | Passed | Downloader, source inventory, model manifest, notices, ignore rules | 20/20 verified. Repeat download reused all 20, manifest SHA-256 unchanged | Distribution review remains open. |
| 1.4 | Passed for loading | Validator, JSON report and tests | 11/11 passed, including official API constructors and a tampered manifest | No audio inference, quality or latency testing. |

## Machine and environment

Apple M5 arm64, macOS 26.5.2, 16 GiB RAM and 332 GiB initially free.
System Python 3.9.6 remains intact. No existing Conda was detected.
Project-local Miniforge 26.11.0-0, Python 3.11.18, pip 25.2, FFmpeg 9.1.0,
libsndfile 1.2.2, torch and torchaudio 2.8.0, NumPy 1.26.4, Numba 0.63.1,
llvmlite 0.46.0, librosa 0.9.1, soundfile 0.14.0, Transformers 4.48.3,
ONNX Runtime 1.32.0 and WavMark 0.0.3. See [pip lock](../requirements.lock)
and [native lock](../conda-osx-arm64.lock) for the full versions. The
environment, installer, dependency caches and checkouts occupy about 3.1 GiB.

OpenVoice 74a1d147b17a and MeloTTS 209145371cff are pinned. Both Whisper
segmentation imports passed with faster-whisper 1.1.1, whisper-timestamped
1.14.2 and openai-whisper 20250625. No ASR checkpoint or VoiceMe transcription
feature was introduced. Japanese and Korean packages, including a bundled
lightweight dictionary, were initially installed from upstream requirements
then removed after isolating English imports. The final lock excludes them.
The [setup notes](../README.md) identify dependency changes and affected paths.

## Asset inventory

| Upstream | Revision prefix | Bytes |
|---|---|---:|
| OpenVoice V2 converter, configuration and five English embeddings | f36e7edfe168 | 131,329,915 |
| MeloTTS English | bb4fb7346d56 | 207,864,236 |
| BERT base uncased | 86b5e0934494 | 441,147,956 |
| WavMark | 0ad3c7b74f64 | 10,019,039 |
| Silero VAD | 446da2ad95fc | 2,204,103 |
| NLTK resources | 550b6625bcef | 4,961,915 |
| Melo CMUdict | 209145371cff | 3,969,309 |
| **Downloaded total** | **20 files** | **801,496,473** |

The total excludes the derived JSON tagger files and filesystem overhead.
[Manifest](../models/model_manifest.json) and [validation results](model_validation_report.json)
record local SHA-256 for each asset. Twelve matched published SHA-256 values
and eight matched Git blob IDs. Neither comparison is a publisher signature.

Strict CPU state loading passed for OpenVoice, MeloTTS and WavMark.
All five finite speaker tensors matched dimensions 1 × 256 × 1. The Silero
CPU session, English G2P resources and tokenizer loaded offline. BERT had no
missing or mismatched required weights. Four unused pooler and sentence
relationship parameters belong to pretraining. Deprecation warnings for
pkg_resources and weight_norm warrant review before upgrading.

MyShell code and both primary model cards declare MIT. Auxiliary terms and
unresolved speaker, data and redistribution rights appear in the
[notices](../THIRD_PARTY_NOTICES.md). No commercial clearance is implied.

## Risks and proposed Phase 2 work

After approval, route Silero and WavMark to pinned local resources and
verify networking is disabled. Use the default VAD path on CPU with a
consented recording. The alternative Whisper branch hardcodes CUDA FP16.
Measure segmentation, speaker extraction, English synthesis, conversion,
memory and latency separately. No personal recording was used in Phase 1.

For browsers, the 801 MB download, peak tensor memory, operator coverage,
dynamic sequence lengths, Python text processing, native audio decoding,
WebGPU availability, cache privacy and license notices require separate
evaluation. CPU loading does not establish browser feasibility.
