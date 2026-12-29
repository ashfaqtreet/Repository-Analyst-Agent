"""Public GitHub reads. Never request a user-supplied host."""
import json
import re
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def parse_repo(value):
    match = re.fullmatch(
        r"https://github\.com/([a-zA-Z0-9-]{1,39})/([\w.-]{1,104})/?",
        value.strip(), re.ASCII | re.I)
    if match:
        owner, name = match.groups()
        name = name.removesuffix(".git")
        if name.strip("."):
            return f"{owner}/{name}"
    raise ValueError("Enter a URL like https://github.com/psf/requests")


def fetch(repo, suffix=""):
    parse_repo("https://github.com/" + repo)
    req = Request("https://api.github.com/repos/" + repo + suffix,
                  headers={"Accept": "application/vnd.github+json",
                           "User-Agent": "RepoPilot-AI"})
    try:
        with urlopen(req, timeout=15) as response:
            return json.load(response)
    except HTTPError as exc:
        if exc.code == 404 and suffix == "/readme":
            return {}
        if exc.code in (403, 429):
            raise ValueError("GitHub access limited. Try again later.") from None
        if exc.code == 404:
            raise ValueError("Repository unavailable. Check the URL and public access.") from None
        raise ValueError(f"GitHub returned HTTP {exc.code}.") from None
    except (OSError, ValueError):
        raise ValueError("GitHub did not respond correctly. Retry later.") from None
