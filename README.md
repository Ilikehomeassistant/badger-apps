# Badger Apps

Apps for the [Pimoroni Badger 2350](https://github.com/pimoroni/badger2350), and a Store app that installs them over WiFi.

**Get them:** https://ilikehomeassistant.github.io/badger-apps/

## Setting up a badge

Copy `store` and `menu` into `apps` on the badge's USB drive (`downloads/starter.zip` has both). The standard menu only shows apps on the USB drive. This one also shows the apps Store installs, which are kept in the badge's own storage. `menu_original` is the standard menu, if you want to go back.

## Adding an app

1. Make a folder with `__init__.py`, `icon.png` (24 x 24) and `app.json` (name, version, description).
2. Don't write `/system/apps/...` in the code. Apps from Store run from `/apps`, and the badge already sets the working folder and import path.
3. Run `python build.py`, then commit and push.

To update an app, change its version in `app.json` and do step 3 again.

Never add `secrets.py`. It has your WiFi password in it.

## Licence

Copyright 2026 Ilikehomeassistant. Everything here is under the [Apache License 2.0](LICENSE), except:

| What | Licence |
| --- | --- |
| `menu_original` | MIT, Copyright (c) 2026 Pimoroni Ltd. An unmodified copy from [badger2350](https://github.com/pimoroni/badger2350). |
| `menu` | MIT, Copyright (c) 2026 Pimoroni Ltd. `__init__.py` and `app.py` have been changed to look in two places for apps, the rest is unmodified. |
| `store/epd.py`, `settings/epd.py` | MIT. A port of a [proposed firmware change](https://github.com/pimoroni/badger2350/pull/35) by finebyte, using a waveform from Waveshare. |
| The striped title bar in RTE News, Settings and Store | MIT, Copyright (c) 2026 Pimoroni Ltd. Adapted from the `list` app in badger2350. |

The zips in `downloads` hold the same files, under the same licences. The full texts are in [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt), and [NOTICE](NOTICE) has the attributions.

RTE News is unofficial and isn't connected with RTÉ. RTÉ's name, trademarks and headlines belong to RTÉ and aren't covered by these licences. The fonts are part of the badge's firmware and aren't included here.
