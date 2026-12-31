# Badger Apps

Apps for the [Pimoroni Badger 2350](https://github.com/pimoroni/badger2350), and a Store app that installs them over WiFi. Made by [atomicdude](https://github.com/Ilikehomeassistant).

**Get them:** https://ilikehomeassistant.github.io/badger-apps/

Tested on a Badger 2350 with firmware v3.1.1. System Stats shows which version yours has.

## What's here

| App | What it does |
| --- | --- |
| Store | Lists the apps here, and installs, updates, opens and deletes them over WiFi. |
| Settings | Joins WiFi with an on-screen keyboard. Also sets the time zone, clock changes and location, and has a page for each app that adds its own settings. |
| RTE News | The latest RTÉ headlines. Unofficial. |
| Dice | Rolls one to five dice. |
| System Stats | Battery, memory, storage, chip temperature and versions. |

## Setting up a badge

1. Download [starter.zip](https://ilikehomeassistant.github.io/badger-apps/downloads/starter.zip) and unzip it. It has two folders, `store` and `menu`.
2. Tap RESET twice on the badge. It shows up as a USB drive called BADGER.
3. Copy your badge's own `apps/menu` somewhere safe, then copy both folders into `apps` on the drive, replacing `menu`.
4. Set up WiFi: either put `WIFI_SSID` and `WIFI_PASSWORD` in `secrets.py` on the drive, or copy on the `settings` folder from [settings.zip](https://ilikehomeassistant.github.io/badger-apps/downloads/settings.zip) and use the Settings app.
5. Eject the drive and open Store from the menu.

The standard menu only shows apps on the USB drive. This one is Pimoroni's menu, changed by atomicdude to also show the apps Store installs, which are kept in the badge's own storage. `menu_original` is the standard menu, if you want to go back.

## If something goes wrong

- **Changes to `secrets.py` do nothing.** Once you've saved something in Settings, the badge uses its own copy and ignores the one on the USB drive. To switch back, choose "Use USB settings" in Settings.
- **An app you copied over USB doesn't change.** If the same app was installed by Store, that copy is used instead. Delete it in Store.
- **"WiFi isn't set up yet".** See step 4 above.
- **"The app list isn't genuine".** What arrived wasn't signed by this store. A WiFi login page can cause it, so try another network. Nothing was installed.
- **"The store sent an old app list".** This can happen for a few minutes after an update. Try again later.
- **Clock stops with "no attribute 'require'".** Settings 1.5 and older saved a file that Clock can't use. Update Settings to 1.6 or newer and open it once. Nothing you've saved is lost.
- **An app has no page in Settings.** Not every app has settings. RTE News needs version 1.3 or newer; what you chose before is still used.
- **An install failed.** The version you had is still there. If the badge lost power part way through, open Store once and it tidies up.
- **Updating Store.** Store can't update itself. Copy the new `store` folder on over USB.
- **Undoing it all.** Copy your saved `menu` folder back, and delete `store` from `apps`. Delete installed apps in Store first, to free up their space.

## How Store checks apps

The list of apps is signed on the author's computer. Store has the public key, checks the signature before using the list, and checks each file against the SHA-256 in it. It also refuses lists older than one it has already seen.

This shows that an app came from this store unchanged. It doesn't limit what an app can do: like any badge app, it can use the whole badge, including your WiFi password. Someone who controls the network can still stop updates from arriving.

## Adding an app

1. Make a folder with `__init__.py`, `icon.png` (24 x 24), `app.json` and `LICENSE.txt`. `app.json` looks like this.

   ```json
   {"name": "Tea Timer", "version": "1.0", "description": "Tells you when the tea is ready."}
   ```
2. Don't write `/system/apps/...` in the code. Apps from Store run from `/apps`, and the badge already sets the working folder and import path.
3. If it has options, add a `settings.json` and they'll show up in the Settings app. See [SETTINGS.md](SETTINGS.md).
4. Add the app to `publishers.json`, with the GitHub account that published it. See [Author badges](#author-badges).
5. Run `pip install cryptography` once, then `python build.py`, then commit and push.

To update an app, change its version in `app.json` and do step 5 again.

`build.py` needs the store's private signing key, which isn't in this repo. It looks in `.badger-store/signing-key.pem` in your home folder, or wherever `BADGER_STORE_KEY` says. To run your own store, make your own key, and change the public key in `store/signed.py` and the address in `store/net.py`.

Never put an old `apps.signed` back, because badges will refuse it. To undo a change, undo the app and run `build.py` again.

Never add `secrets.py` or the signing key. `secrets.py` has your WiFi password in it.

## Author badges

Store and the website show who published each app, as a small badge. It's the GitHub account that opened the pull request that added the app, or that pushed it, whatever the app itself or its commits say. It doesn't mean the app has been checked or is safe.

The accounts are in `publishers.json`, which is only changed by hand, so an update from someone else doesn't change an app's badge. `python publishers.py dice` shows what GitHub says about an app. `build.py` stops if an app isn't listed.

The badge shows the GitHub username, unless the repo's owner has set another name for that account under `names`. Two accounts can't have the same name, or ones that look alike.

The badge goes by the app's folder name. If you copy your own app on over USB with the same folder name as one in the store, Store shows the store's badge on it.

## Licence

Copyright 2026 atomicdude (Ilikehomeassistant). Everything here is under the [Apache License 2.0](LICENSE), except:

| What | Licence |
| --- | --- |
| `menu_original` | MIT, Copyright (c) 2026 Pimoroni Ltd. An unmodified copy from [badger2350](https://github.com/pimoroni/badger2350). |
| `menu` | MIT, Copyright (c) 2026 Pimoroni Ltd. Pimoroni's menu, changed by atomicdude: `__init__.py` and `app.py` look in two places for apps, the rest is unmodified. |
| `store/epd.py`, `settings/epd.py` | MIT. A port of a [proposed firmware change](https://github.com/pimoroni/badger2350/pull/35) by finebyte, using a waveform from Waveshare. |
| The striped title bar in RTE News, Settings, Store and System Stats | MIT, Copyright (c) 2026 Pimoroni Ltd. Adapted from the `list` app in badger2350. |

Each app's `LICENSE.txt` has the licences for that app, and is included in the downloads and when Store installs it. The full texts are also in [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt), and [NOTICE](NOTICE) has the attributions.

RTE News is unofficial and isn't connected with RTÉ. RTÉ's name, trademarks and headlines belong to RTÉ and aren't covered by these licences. The fonts are part of the badge's firmware and aren't included here.
