# File Extension Lookup for NVDA

Look up an unfamiliar extension without opening the file or sending a query over the network. The add-on includes 2,421 extensions and 2,683 possible meanings. It reports the English name, localized file type and description, suggested applications and source. Some descriptions are machine translated. Suggestions are informational and cannot establish file safety.

## Review and maintenance

This repository contains the source for version 0.4.1 beta. Start with [the NVDA entry point](addon/globalPlugins/uzantiBilgi/__init__.py), [search](addon/globalPlugins/uzantiBilgi/lookup.py) and [signed update validation](addon/globalPlugins/uzantiBilgi/updates.py). Build from the repository root with Python 3.12 and `python build.py`. This runs the lookup tests before packaging. To check the signed sample, install cryptography and run `python test_updates.py`.

[Monthly review](https://github.com/cihan-yazici53/uzantiBilgi/actions/workflows/catalog.yml) runs on the first of the month at 07:17 UTC. Run `python review.py` with PyYAML and cryptography to reproduce it. It checks the signed baseline, compares [mime-db](https://github.com/jshttp/mime-db) with [IANA](https://www.iana.org/assignments/media-types/), and reads [GitHub Linguist](https://github.com/github-linguist/linguist). It uses translated templates without an AI service. The review archive includes source license notices. Multiple meanings and changes require review. The workflow cannot sign or install updates.

## Türkçe

NVDA menüsünde Araçlar → Uzantı Bilgi üzerinden arama yapabilirsiniz. Varsayılan kısayol yoktur. Girdi Hareketleri üzerinden tuş atayabilirsiniz.

Her ayın ilk günü Türkiye saatiyle 10.17 için planlanan taramanın [Türkçe raporunu](AylikTarama/Son-Rapor.txt) ve [inceleme paketini](AylikTarama/review.zip) burada bulabilirsiniz. Paket yalnızca inceleme içindir. Eklentiye kurulmaz.

## Getting started

Install uzantiBilgi-0.4.1.nvda-addon and restart NVDA. Choose NVDA menu → Tools → File Extension Lookup → Search for an extension. Type mp3 and press Enter. Try udf to explore multiple meanings or tar.gz for a compound extension.

No global gesture is assigned by default. Use Preferences → Input Gestures → File Extension Lookup → Open File Extension Lookup to assign your own. F1 opens help inside the dialog.

## Languages

The interface, results, help and add-on metadata follow NVDA’s language. This release covers the 64 interface options in NVDA 2026.3.2, including regional variants. Some variants share a base translation. Aragonese uses shorter descriptions based on file categories. Other languages fall back to English.

[English](addon/doc/en/readme.html) · [Español](addon/doc/es/readme.html) · [Türkçe](addon/doc/tr/readme.html)

## Changes in 0.4.1 beta

The File Extension Lookup submenu under Tools lets you inspect the version, import a signed .ubcat file, restore the previous catalog or save an extension suggestion as a local text file. Search is the first command, followed by catalog actions. Online checks are disabled in this local beta. The signed sample is available here for testing. This beta does not download new records or file issues automatically.

Catalog 1 is bundled with the add-on. The local catalog 2 sample adds qoi in every language. After importing it, search for qoi to confirm the update. Restore the previous version to test rollback. No NVDA restart is required for catalog changes. Catalog storage is under the NVDA profile in uzantiBilgiCatalog.

### Local release maintenance

On the publishing Windows account, run publisher.py with an increasing integer version and a cumulative JSON change list, for example python publisher.py 2 sources/catalog-2.json. It requires cryptography and pywin32. The update package and signed metadata are written under local-catalog. The signing key is protected by Windows DPAPI in %LOCALAPPDATA%/UzantiBilgiPublisher. Keep the account and key backed up securely. The public verification key is included in the add-on. Never distribute the private key. Run python test_updates.py after generating the sample catalog. Only the publisher needs pywin32.

The weekly scheduler is opt-in and disabled at build time here. A future online release needs a verified public host, a published signed manifest and matching catalog file, and end-to-end network testing. The current automated test uses a local transport.
 
## Building

Run python tests.py and python build.py with Python 3.12. The package includes the base catalogs and translation files. No third-party Python runtime dependencies are needed beyond NVDA. To regenerate the Turkish catalog, install PyYAML 6 and run python catalog.py. Keep translated entries aligned with the Turkish extension and name pairs before rebuilding. The test suite checks this alignment.

## Credits

Cihan Yazıcı. The original 551 entries are from Uzantı Bilgi 1.1. Additional records use [GitHub Linguist](https://github.com/github-linguist/linguist) and [Shared MIME-info](https://freedesktop.org/wiki/Software/shared-mime-info/). See the [MIT notice](addon/doc/tr/Linguist.txt), [MIME copyright notice](addon/doc/tr/mime.txt) and [GPL text](addon/doc/tr/GPL.txt). Some translations were prepared offline using Argos Translate and NLLB-200 distilled 600M. No translation engine is included in the add-on.

