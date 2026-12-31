"""Who published each app, for the author badges in Store and on the website.

publishers.json has the GitHub account for each app folder, and optionally a
name to show for an account. build.py reads it, so building needs no internet.
It's only ever changed by hand. To see what GitHub says about an app:

    python publishers.py dice

That looks up who opened the pull request that added the app, or who pushed it.
It doesn't use the names in git commits, as anyone can set those to anything.
"""
import json
import pathlib
import re
import subprocess
import sys
import urllib.request

ROOT = pathlib.Path(__file__).parent
FILE = "publishers.json"
REPO = "Ilikehomeassistant/badger-apps"
BRANCH = "main"
LOOKALIKES = str.maketrans("0l1", "oii")


def _plain(name):
    # The same for names that could be mistaken for each other
    return re.sub("[^a-z0-9]", "", name.lower()).translate(LOOKALIKES)


def _no_repeats(pairs):
    # JSON quietly keeps the last of two entries with the same name
    if len(set(k for k, _ in pairs)) != len(pairs):
        raise ValueError("the same name is in there twice")
    return dict(pairs)


def load(text, folders):
    # {folder: {"author": name to show, "github": account}}. Stops the build if
    # anything is missing or unclear.
    try:
        found = json.loads(text, object_pairs_hook=_no_repeats)
        apps, names = found["apps"], found["names"]
        if not all(isinstance(v, str) for d in (apps, names) for v in d.values()):
            raise ValueError("everything has to be text")
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise SystemExit(f"{FILE} can't be used: {e!r}")

    for folder in folders:
        if folder not in apps:
            raise SystemExit(f"{folder}: no publisher in {FILE}. Run python publishers.py {folder}, "
                             "check the answer, then add the GitHub account under \"apps\".")
    for folder in apps:
        if folder not in folders:
            raise SystemExit(f"{FILE} has {folder}, which isn't an app here. Take it out, so that a "
                             "new app with that name can't be shown as theirs.")

    taken = {}
    shown = {}
    for account in sorted(set(apps.values()) | set(names)):
        if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", account):
            raise SystemExit(f"{FILE}: {account!r} isn't a GitHub username")
        name = shown[account] = names.get(account, account)
        if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9 ._-]{0,38}[A-Za-z0-9._-])?", name):
            raise SystemExit(f"{FILE}: the name for {account} should be up to 40 plain letters, numbers, spaces and . _ -")
        for used in {_plain(account), _plain(name)}:
            other = taken.setdefault(used, account)
            if other != account:
                raise SystemExit(f"{FILE}: {other} and {account} would show the same name, or one too alike. "
                                 "Give one of them a different name under \"names\".")
    return {folder: {"author": shown[apps[folder]], "github": apps[folder]} for folder in folders}


def _github(path):
    request = urllib.request.Request(f"https://api.github.com/repos/{REPO}/{path}",
                                     headers={"Accept": "application/vnd.github+json", "User-Agent": "python"})
    with urllib.request.urlopen(request, timeout=30) as r:
        return json.load(r)


def _git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)


def _has(commit, other):
    # Is other part of the history of commit?
    return _git("merge-base", "--is-ancestor", other, commit).returncode == 0


def look_up(folder):
    # (GitHub account or None, how we know)
    added = _git("log", "-1", "--diff-filter=A", "--format=%H", f"origin/{BRANCH}", "--", f"{folder}/__init__.py").stdout.strip()
    if not added:
        return None, f"it isn't in origin/{BRANCH}. Run git fetch, or if it's your own new app, use your account"
    for pull in _github(f"commits/{added}/pulls"):
        if pull["merged_at"] and pull["base"]["ref"] == BRANCH and pull["base"]["repo"]["full_name"] == REPO:
            return pull["user"]["login"], f"opened pull request #{pull['number']}, which added it"
    for push in _github(f"activity?ref=refs/heads/{BRANCH}&per_page=100"):
        new = push["before"].strip("0") == "" or not _has(push["before"], added)
        if push["activity_type"] in ("push", "branch_creation") and new and _has(push["after"], added):
            return push["actor"]["login"], f"pushed commit {added[:7]}, which added it, on {push['timestamp'][:10]}"
    return None, "GitHub doesn't say. Check by hand"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Which app? For example: python publishers.py dice")
    for name in sys.argv[1:]:
        who, why = look_up(name.strip("/\\"))
        print(f"{name}: {who or 'unknown'} ({why})")
