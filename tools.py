"""Read-only tools run once per analysis, before model inference."""
import base64
import re
from time import monotonic
from github_client import fetch


def repository_info(repo):
    data = fetch(repo)
    return dict(name=data["name"], owner=data["owner"]["login"],
                description=data.get("description") or "No description",
                stars=data["stargazers_count"], forks=data["forks_count"],
                open_items=data["open_issues_count"], branch=data["default_branch"])


def language_analyzer(repo):
    raw = fetch(repo, "/languages")
    total = sum(raw.values())
    return {name: round(count * 100 / total, 2)
            for name, count in sorted(raw.items(), key=lambda pair: -pair[1])
            if total}


def readme_reader(repo):
    data = fetch(repo, "/readme")
    if not data:
        return {"summary": "No README found.", "text": ""}
    if data.get("encoding") != "base64" or not data.get("content"):
        return {"summary": "README empty or too large for this endpoint.", "text": ""}
    raw = base64.b64decode(data["content"]).decode("utf-8", "replace")
    prose = re.sub(r" +", " ", re.sub(r"<[^>]+>|!\[.*?\]\(.*?\)", "", raw[:12000]))
    lines = [s.strip() for s in prose.splitlines()
             if len(s.strip()) > 30 and not s.startswith(("#", "[!", "http"))]
    return {"summary": " ".join(lines[:4])[:600] or raw[:400] or "Empty README",
            "text": raw[:12000]}


def collect(repo, log):
    result = {}
    for key, fn in (("info", repository_info), ("languages", language_analyzer),
                    ("readme", readme_reader)):
        start = monotonic()
        status = "OK"
        try:
            result[key] = fn(repo)
        except Exception as error:
            status = str(error) if type(error) is ValueError else "Invalid GitHub response"
            if key == "info":
                raise ValueError(status) from None
        finally:
            log.append(f"{fn.__name__} · {status} · {monotonic()-start:.2f}s")
    return result
