# File Extension Lookup for NVDA

Look up an unfamiliar extension without opening the file or sending a query over the network. The add-on includes 2,929 extensions and 3,191 possible meanings. It reports the English name, localized file type and description, suggested applications and source. Some descriptions are machine translated. Suggestions are informational and cannot establish file safety.

## Review and maintenance

This repository contains the source for version 1.0.0. Start with [the NVDA entry point](addon/globalPlugins/uzantiBilgi/__init__.py), [search](addon/globalPlugins/uzantiBilgi/lookup.py) and [signed update validation](addon/globalPlugins/uzantiBilgi/updates.py). Build from the repository root with Python 3.12 and `python build.py`. This runs the lookup tests before packaging. To check the signed sample, install cryptography and run `python test_updates.py`.

[Monthly review](https://github.com/cihan-yazici53/uzantiBilgi/actions/workflows/catalog.yml) runs on the first of the month at 07:17 UTC. Run `python review.py` with PyYAML and cryptography to reproduce it. It checks the signed baseline, compares [mime-db](https://github.com/jshttp/mime-db) with [IANA](https://www.iana.org/assignments/media-types/), and reads [GitHub Linguist](https://github.com/github-linguist/linguist). It uses translated templates without an AI service. The review archive includes source license notices. Multiple meanings and changes require review. The workflow cannot sign or install updates.

## Türkçe

NVDA menüsünde Araçlar → Dosya Uzantısı Bilgi üzerinden arama yapabilirsiniz. Varsayılan kısayol yoktur. Girdi Hareketleri üzerinden tuş atayabilirsiniz.

Her ayın ilk günü Türkiye saatiyle 10.17 için planlanan taramanın [Türkçe raporunu](AylikTarama/Son-Rapor.txt) ve [inceleme paketini](AylikTarama/review.zip) burada bulabilirsiniz. Paket yalnızca inceleme içindir. Eklentiye kurulmaz.

## Getting started

Requires NVDA 2025.1 or later. Download [version 1.0.0](https://github.com/cihan-yazici53/uzantiBilgi/releases/download/v1.0.0/uzantiBilgi-1.0.0.nvda-addon).

Install uzantiBilgi-1.0.0.nvda-addon and restart NVDA. Choose NVDA menu → Tools → File Extension Lookup → Search for an extension. Type mp3 and press Enter. Try udf to explore multiple meanings or tar.gz for a compound extension.

No global gesture is assigned by default. Use Preferences → Input Gestures → File Extension Lookup → Open File Extension Lookup to assign your own. F1 opens help inside the dialog.

## Languages

The interface, results, help and add-on metadata follow NVDA’s language. This release covers the 64 interface options in NVDA 2026.3.2, including regional variants. Some variants share a base translation. Aragonese uses shorter descriptions based on file categories. Other languages fall back to English.

[English](addon/doc/en/readme.html) · [Español](addon/doc/es/readme.html) · [Türkçe](addon/doc/tr/readme.html)

## Updates, privacy and feedback

Catalog 3 ships with the add-on. It includes QOI and 507 additional extensions matched against registered media types. The generic application/octet-stream label alone was insufficient to identify ten candidates. Catalog 4 adds both recorded meanings for .ac and .mpg4, bringing the total to 2,931 extensions and 3,195 entries.

Searches work offline. Choose Tools → File Extension Lookup to check now or opt into weekly checks. When NVDA is running, checks request signed metadata from raw.githubusercontent.com. A newer catalog is downloaded and verified before use. GitHub receives ordinary connection data such as your IP address. The add-on sends no searches, file paths or file contents. Checks are off by default. Catalogs contain data only. Restore the previous catalog to undo an update and turn off weekly checks.

For offline import, download [catalog 4](local-catalog/catalog-4.ubcat). For suggestions, choose the local text option or open [GitHub Issues](https://github.com/cihan-yazici53/uzantiBilgi/issues/new). Issues are public. Include only the extension, the expected format and a public reference. For bugs, include NVDA and add-on versions and reproduction steps. Do not include personal information.

## Maintainer notes

Cihan Yazıcı reviews candidates before signing. The monthly review archive cannot be installed by NVDA. On the authorized Windows account, use publisher.py with cryptography and pywin32 and an increasing version number. Supply all reviewed additions relative to the bundled catalog. The private signing key stays protected by Windows DPAPI. Publish the signed catalog and matching latest.signed together after verifying the data. Never upload the private key.

## Building

Run python build.py in the repository root. The package needs no additional installation of Python modules in NVDA. The catalog.py tool regenerates the historical Turkish base only. Keep translated data and reviewed extensions aligned.

## Credits

Cihan Yazıcı. The original 551 entries are from Uzantı Bilgi 1.1. Additional records use [GitHub Linguist](https://github.com/github-linguist/linguist) and [Shared MIME-info](https://freedesktop.org/wiki/Software/shared-mime-info/). See the [MIT notice](addon/doc/tr/Linguist.txt), [MIME copyright notice](addon/doc/tr/mime.txt) and [GPL text](addon/doc/tr/GPL.txt). Some translations were prepared offline using Argos Translate and NLLB-200 distilled 600M. No translation engine is included in the add-on.


Additional MIME associations use [mime-db](https://github.com/jshttp/mime-db) under its [MIT license](addon/doc/tr/mime-db.txt) and the [IANA registry](https://www.iana.org/assignments/media-types/).
