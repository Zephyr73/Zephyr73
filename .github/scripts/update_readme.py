import json
import os
import re
import urllib.request
from collections import Counter

USERNAME = "Zephyr73"
MAX_PROJECTS = 4
MAX_LANGUAGES = 5
EXCLUDE_REPOS = {USERNAME.lower()}
EXCLUDE_LANGUAGES = set()  # e.g. {"HTML", "CSS", "Makefile"}
README_PATH = "README.md"

TOKEN = os.environ.get("GITHUB_TOKEN", "")


def api_get(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-readme-updater",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_own_repos():
    repos = []
    page = 1
    while True:
        url = (
            f"https://api.github.com/users/{USERNAME}/repos"
            f"?type=owner&sort=pushed&direction=desc&per_page=100&page={page}"
        )
        batch = api_get(url)
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    filtered = [
        r
        for r in repos
        if not r.get("fork")
        and not r.get("archived")
        and r["name"].lower() not in EXCLUDE_REPOS
    ]
    filtered.sort(key=lambda r: r.get("pushed_at") or "", reverse=True)
    return filtered


def sanitize_cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def build_recent_projects(repos) -> str:
    rows = [
        "| Repository | Language | Description |",
        "| :--- | :--- | :--- |",
    ]
    for r in repos[:MAX_PROJECTS]:
        name = r["name"]
        url = r["html_url"]
        lang = f"`{r['language']}`" if r.get("language") else "-"
        desc = sanitize_cell(r.get("description") or "-")
        rows.append(f"| [{name}]({url}) | {lang} | {desc} |")
    return "\n".join(rows)


def build_top_languages(repos) -> str:
    totals = Counter()
    for r in repos:
        langs = api_get(r["languages_url"])
        for lang, size in langs.items():
            if lang not in EXCLUDE_LANGUAGES:
                totals[lang] += size

    top = [f"`{lang}`" for lang, _ in totals.most_common(MAX_LANGUAGES)]
    return " ".join(top)


def replace_section(content: str, marker: str, replacement: str) -> str:
    pattern = re.compile(
        rf"(<!-- {marker}:START -->).*?(<!-- {marker}:END -->)",
        re.DOTALL,
    )
    return pattern.sub(rf"\1\n{replacement}\n\2", content)


def main():
    repos = get_own_repos()
    projects_md = build_recent_projects(repos)
    languages_md = build_top_languages(repos)

    with open(README_PATH, "r", encoding="utf-8") as f:
        readme = f.read()

    updated = replace_section(readme, "RECENT_PROJECTS", projects_md)
    updated = replace_section(updated, "TOP_LANGUAGES", languages_md)

    if updated != readme:
        with open(README_PATH, "w", encoding="utf-8") as f:
            f.write(updated)


if __name__ == "__main__":
    main()
