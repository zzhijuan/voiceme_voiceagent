# Third-party notices for local evaluation

The exact code revisions are in scripts/setup_environment.py. The source
URL, revision, declared license, download timestamp, size and digest for
each asset are in models/model_manifest.json. The following records reflect
upstream declarations. They are not independent clearance for distribution.

| Material | Evidence and handling |
|---|---|
| OpenVoice code and V2 converter, config and embeddings | [Code license](https://github.com/myshell-ai/OpenVoice/blob/74a1d147b17a8c3092dd5430504bd83ef6c7eb23/LICENSE) and [V2 card](https://huggingface.co/myshell-ai/OpenVoiceV2/tree/f36e7edfe1684461a8343844af60babc2efbb727) declare MIT. The card expressly mentions commercial use. |
| MeloTTS and English checkpoint | [Code license](https://github.com/myshell-ai/MeloTTS/blob/209145371cff8fc3bd60d7be902ea69cbdb7965a/LICENSE) and [English card](https://huggingface.co/myshell-ai/MeloTTS-English/tree/bb4fb7346d566d277ba8c8c7dbfdf6786139b8ef) declare MIT. The local English import adaptations are described in README.md. |
| WavMark checkpoint | [Model card](https://huggingface.co/M4869/WavMark) declares MIT. This is the model selected by wavmark 0.0.3. |
| Silero VAD | [Repository license](https://github.com/snakers4/silero-vad/blob/446da2ad95fc90d67a3b12e12ea3f5410b9b3ec4/LICENSE) is MIT. The upstream ONNX file is used as published. |
| English BERT and tokenizer | [Google BERT](https://huggingface.co/google-bert/bert-base-uncased/blob/86b5e0934494bd15c9632b12f734a8a67f723594/LICENSE) is Apache-2.0. Retain applicable notices, license and change records if distributing. |
| NLTK resources | [Pinned index](https://github.com/nltk/nltk_data/blob/550b6625bcef1f2abff2ff770a5a0d272c9c6b2a/index.xml) lists MIT for both English taggers. CMUdict 0.6, including the text copy in Melo, is copyright 1998 Carnegie Mellon University. Its header allows unrestricted research and commercial use and requests attribution. |

Retain the applicable copyright and permission notices with MIT material.
Commercial browser delivery would copy weights to users. Before release,
confirm per-file coverage for speaker embeddings, provenance and speaker
rights, auxiliary data bundled by g2p_en, all transitive licenses and
required notices. The native FFmpeg build is GPL and is not a browser
deliverable. No browser redistribution or legal clearance is claimed.

## MyShell source notices

Copyright 2024 MyShell.ai

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

Copyright (c) 2024 MyShell.ai

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.