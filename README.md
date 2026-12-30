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

## Credits

`menu` and `menu_original` are from Pimoroni's [badger2350](https://github.com/pimoroni/badger2350) (MIT, licence included). `menu` has been changed to look in two places for apps.

`epd.py` ports a [proposed firmware change](https://github.com/pimoroni/badger2350/pull/35) by finebyte, using a waveform from Waveshare (licence in the file). RTE News is unofficial and isn't connected with RTÉ.
