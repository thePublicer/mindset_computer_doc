#!/usr/bin/env python3
"""Check the links between the documents: each file, and each heading in it, must exist."""
import glob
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


def main():
    os.chdir(ROOT)
    links = bad = 0
    for page in sorted(glob.glob("**/*.md", recursive=True)):
        with open(page, encoding="utf-8") as f:
            text = re.sub(r"```.*?```", "", f.read(), flags=re.S)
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
    print(f"{links} links, {bad} bad")
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
