# NEWTON — Third-party notices

NEWTON's original project code is offered under the MIT License in LICENSE.
This does not relicense third-party software, models, or assets.

## Direct dependencies (installed separately)

| Component | License | Upstream license or project |
|---|---|---|
| Vosk API | Apache-2.0 | https://github.com/alphacep/vosk-api |
| Vosk English US small model 0.15 | Apache-2.0 | https://alphacephei.com/vosk/models |
| python-sounddevice | MIT | https://github.com/spatialaudio/python-sounddevice/blob/master/LICENSE |
| Python and standard library | PSF License and component notices | https://docs.python.org/3/license.html |

Vosk API and its English speech model are provided by their respective
upstream authors and are not part of NEWTON's original MIT-licensed code.
Apache License 2.0: https://www.apache.org/licenses/LICENSE-2.0

## Optional local AI (installed separately by the user)

* Ollama — MIT: https://github.com/ollama/ollama/blob/main/LICENSE
* Qwen2.5-0.5B-Instruct — Apache-2.0: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/blob/main/LICENSE
  Check the license delivered with the exact Ollama model artifact as well.

## Distribution scope

This notice is for the source-only release, without the Python virtual
environment, Vosk model archive, Ollama or packaged native libraries.
All third-party components remain under their upstream licenses.
Preserve their license texts and attribution and review the resolved
transitive dependencies and their native libraries before any bundled EXE
or installer distribution. This preliminary direct dependency inventory
is not a complete software bill of materials or legal compliance audit.

## Focus typography

Cormorant Garamond Regular is bundled in `assets/FocusFont.ttf` under the SIL Open Font License 1.1. The full upstream notice is in `assets/FocusFont-LICENSE.txt`. The file is included in the standalone bundle.

The RC.2 runtime does not include Pillow or pystray. Previously generated static project icon assets are included as data only.
