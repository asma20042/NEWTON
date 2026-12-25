> Historical dependency review of the earlier version. RC.2 removes Pillow and pystray; the remaining exact locks are unchanged and audited afresh during Windows build. The historical table is not current audit evidence.

# NEWTON — Runtime dependency review

**Version:** 1.0.0-rc.1  
**Review date:** 2026-12-07  
**Target:** Windows x64, CPython 3.11

The supplied runtime lock contains 16 unique, exact version pins and SHA-256
digests. Each digest was matched against the listed distribution archive
on the corresponding official PyPI release page. Native wheels match the
Windows x64 / CPython 3.11 target where applicable. The srt dependency is
a source distribution; setup uses separately hash-pinned build tools and
does not use automatic isolated build dependency resolution.

| Package | Version | Official reference | Archive hash |
| --- | --- | --- | --- |
| certifi | 2026.11.20 | [PyPI release](https://pypi.org/project/certifi/2026.11.20/) | Matched |
| cffi | 2.1.1 | [PyPI release](https://pypi.org/project/cffi/2.1.1/) | Matched |
| charset-normalizer | 3.5.3 | [PyPI release](https://pypi.org/project/charset-normalizer/3.5.3/) | Matched |
| colorama | 0.4.6 | [PyPI release](https://pypi.org/project/colorama/0.4.6/) | Matched |
| idna | 3.21 | [PyPI release](https://pypi.org/project/idna/3.21/) | Matched |
| pillow | 13.0.0 | [PyPI release](https://pypi.org/project/pillow/13.0.0/) | Matched |
| pycparser | 3.12 | [PyPI release](https://pypi.org/project/pycparser/3.12/) | Matched |
| pystray | 0.19.5 | [PyPI release](https://pypi.org/project/pystray/0.19.5/) | Matched |
| requests | 2.34.2 | [PyPI release](https://pypi.org/project/requests/2.34.2/) | Matched |
| six | 1.17.0 | [PyPI release](https://pypi.org/project/six/1.17.0/) | Matched |
| sounddevice | 0.5.6 | [PyPI release](https://pypi.org/project/sounddevice/0.5.6/) | Matched |
| srt | 3.5.3 | [PyPI release](https://pypi.org/project/srt/3.5.3/) | Matched |
| tqdm | 4.70.1 | [PyPI release](https://pypi.org/project/tqdm/4.70.1/) | Matched |
| urllib3 | 2.8.0 | [PyPI release](https://pypi.org/project/urllib3/2.8.0/) | Matched |
| vosk | 0.3.45 | [PyPI release](https://pypi.org/project/vosk/0.3.45/) | Matched |
| websockets | 17.4 | [PyPI release](https://pypi.org/project/websockets/17.4/) | Matched |

SHA-256 of the supplied lock file:

```text
9f89b25a2c61108ab652ee566b0704bb4d93ecf5fabccfd79fd7efcd6d44c320
```

The maintainer supplied a Windows pip-audit screenshot showing
"No known vulnerabilities found" and "Audit passed for currently known
package advisories, not a safety guarantee." This is evidence of the shown
audit result, not an independently reproduced audit of all native components.

No independent Windows VM run, native DLL review, signed executable scan,
or network traffic capture was performed in the development environment.
Hash matches establish consistency with the referenced distributions,
not absence of malicious behavior or unknown vulnerabilities. Review
future dependency updates and run the audit again before each release.
