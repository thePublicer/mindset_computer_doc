#!/usr/bin/env python3
"""Check the links between the documents: each file, and each heading in it, must exist."""
import glob
import html.parser
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def anchors(path):
    """The names that GitHub gives to a document's headings."""
    found, seen, code = set(), {}, False
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("```"):
                code = not code
            heading = re.match(r"#+ (.*)", line)
            if heading and not code:
                text = re.sub(r"\[([^]]*)\]\([^)]*\)", r"\1", heading[1]).strip().lower()
                text = re.sub(r"[^\w\- ]", "", text).replace(" ", "-")
                count = seen.get(text, 0)
                seen[text] = count + 1
                found.add(f"{text}-{count}" if count else text)
            found.update(re.findall(r'(?:id|name)="([^"]+)"', line))
    return found


class _IndexParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if "id" in d:
            self.ids.add(d["id"])
        if tag == "a" and "href" in d:
            self.hrefs.append(d["href"])


def check_index():
    """Verify every local link and anchor in index.html, and README.md doc coverage."""
    links = bad = 0
    if not os.path.isfile("index.html"):
        return links, bad
    with open("index.html", encoding="utf-8") as f:
        parser = _IndexParser()
        parser.feed(f.read())

    index_md_targets = set()
    for href in parser.hrefs:
        if re.match(r"https?:|mailto:", href):
            continue
        links += 1
        if href.startswith("#"):
            if href[1:] not in parser.ids:
                bad += 1
                print(f"index.html: {href}: no such anchor")
            continue
        path, _, _ = href.partition("#")
        if path == "tools/":
            if os.path.isfile(os.path.join("tools", "README.md")):
                index_md_targets.add("tools/README.md")
            else:
                bad += 1
                print(f"index.html: {href}: missing tools/README.md")
        elif os.path.isfile(path):
            continue
        elif path.endswith(".html") and os.path.isfile(path[:-5] + ".md"):
            index_md_targets.add(path[:-5] + ".md")
        else:
            bad += 1
            print(f"index.html: {href}: no such file")

    if os.path.isfile("README.md"):
        with open("README.md", encoding="utf-8") as f:
            readme = f.read()
        if "## All Documents" in readme and "## Quick Hardware Specifications" in readme:
            section = readme.split("## All Documents", 1)[1].split("## Quick Hardware Specifications", 1)[0]
            for doc in sorted(set(re.findall(r"\]\(((?:docs|tools)/[^)#]+\.md)\)", section))):
                if doc not in index_md_targets:
                    bad += 1
                    print(f"index.html: missing README doc {doc}")

    return links, bad


def main():
    os.chdir(ROOT)
    links = bad = 0
    for page in sorted(glob.glob("**/*.md", recursive=True)):
        with open(page, encoding="utf-8") as f:
            raw = f.read()
        if "{{" in raw or "{%" in raw:
            bad += 1
            print(f"{page}: contains Liquid syntax ('{{{{' or '{{%') which breaks Jekyll")
        text = re.sub(r"```.*?```", "", raw, flags=re.S)
        for link in re.findall(r"\]\(([^)\s]+)\)", text):
            if re.match(r"https?:|mailto:", link):
                continue
            links += 1
            path, _, anchor = link.partition("#")
            target = os.path.normpath(os.path.join(os.path.dirname(page), path)) if path else page
            if not os.path.exists(target):
                bad += 1
                print(f"{page}: {link}: no such file")
            elif anchor and target.endswith(".md") and anchor not in anchors(target):
                bad += 1
                print(f"{page}: {link}: no such heading")
    idx_links, idx_bad = check_index()
    links += idx_links
    bad += idx_bad
    print(f"{links} links, {bad} bad")
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
