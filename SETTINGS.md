# Adding your app's settings to the Settings app

Put a file called `settings.json` in your app's folder. When Settings is opened, your app gets a page under **App settings**. Settings only reads the file, it doesn't run any of your app's code.

Your app reads the saved values itself, so it still works with its defaults when Settings isn't installed.

## Example

An app in a folder called `Tea_Timer` has this `settings.json`:

```json
{
  "format": 1,
  "title": "Tea Timer",
  "fields": [
    {"key": "minutes", "title": "Brew for", "type": "number", "default": 4, "min": 1, "max": 20},
    {"key": "flash", "title": "Flash when ready", "type": "toggle", "default": true},
    {"key": "size", "title": "Text size", "type": "choice", "default": "big",
     "options": [["small", "Small"], ["big", "Big"]]},
    {"key": "name", "title": "Your name", "type": "text", "default": "", "max": 20},
    {"key": "api_key", "title": "API key", "type": "secret"}
  ]
}
```

And this in its `__init__.py`:

```python
config = {}
State.load("tea_timer_config", config)

minutes = config.get("minutes", 4)
flash = config.get("flash", True)
size = config.get("size", "big")
name = config.get("name", "")
api_key = config.get("api_key", "")
```

The name to load is **your folder's name in lower case, then `_config`**. Values that haven't been changed may be missing, so always give `get` the same default as in `settings.json`. Start with an empty `config`, as here: `State.load` saves whatever you give it if nothing is there yet, so defaults put in it would stick even if a later version of your app changed them.

Settings checks what it saves. If you need to be sure of a value, for example after changing its limits in a new version, check it in your app too.

[RTE_News](RTE_News) is a real app that does this.

## The file

| Name | What it is |
| --- | --- |
| `format` | Always `1`. If the format ever changes in a way that breaks older versions of Settings, this will go up, and they will ask for a newer Settings app. |
| `title` | The name of your app's page. |
| `fields` | A list of 1 to 16 settings, in the order to show them. |

Every field has a `key` (the name it's saved under), a `title` (what's shown) and a `type`:

| `type` | Value | `default` | Also has |
| --- | --- | --- | --- |
| `toggle` | `True` or `False` | Needed | |
| `choice` | The value of the chosen option | Needed, and must be one of the options | `options`: a list of 1 to 32 `[value, label]` pairs. Values are text or whole numbers. |
| `number` | A whole number | Needed | `min` and `max`, optional. Add `"decimals": true` to allow numbers like 1.5. |
| `text` | Text | Needed, can be `""` | `max`: the most characters, up to 200. Normally 63. |
| `secret` | Text, `""` until it's set | Not allowed | `max`, as for `text`. |

Titles, keys and labels can have up to 40 characters, and the file up to 4096 bytes. Names Settings doesn't know are ignored.

If anything is wrong with the file, the page says what and none of its settings can be changed. Other apps aren't affected. For apps in this repo, `build.py` makes the same checks.

## Installing and deleting

- The page is there whenever the app is, whether it came from Store or over USB.
- If an app is both in `/apps` (from Store) and `/system/apps` (over USB), the one in `/apps` is the one that runs, so only its `settings.json` counts. If it doesn't have one, there's no page.
- **Saved values are kept when an app is deleted**, and are used again if it's reinstalled. To erase them, choose "Reset to defaults" on the app's page before deleting it. Do this for apps that have a saved secret.
- Two apps whose folder names differ only in capitals would share settings, so pick a name that isn't taken.
- Don't rename a `key` or your folder in an update, or people's saved values will be left behind.

## Secrets aren't locked away

`secret` only stops a saved value being shown on the screen. It's visible while it's typed in, and it's stored as plain text in the badge's own storage, where every app can read it. This isn't a security boundary: only install apps you trust, and use a key you can cancel.
