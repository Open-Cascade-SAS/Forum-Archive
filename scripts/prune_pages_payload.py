#!/usr/bin/env python3

from __future__ import annotations

import argparse
import html
import re
import shutil
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--site-root", required=True)
    parser.add_argument("--skip-list", required=True)
    parser.add_argument("--release-url", required=True)
    return parser.parse_args()


def load_patterns(path: Path) -> list[str]:
    patterns: list[str] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        patterns.append(line)
    return patterns


def inside_root(root: Path, path: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def remove_path(path: Path) -> None:
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)


def build_archive_notice_html(release_url: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Attachment Available In Release Archive</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f4f7fb;
      --panel: #ffffff;
      --line: #c8d5e2;
      --text: #16324a;
      --muted: #587188;
      --accent: #0d6aa8;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      min-height: 100vh;
      display: grid;
      place-items: center;
      background: linear-gradient(180deg, #edf4fb 0%, var(--bg) 100%);
      color: var(--text);
      font: 16px/1.55 Arial, sans-serif;
      padding: 24px;
    }}
    main {{
      max-width: 760px;
      width: 100%;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 18px;
      padding: 28px;
      box-shadow: 0 14px 40px rgba(25, 55, 87, 0.08);
    }}
    h1 {{ margin: 0 0 12px; font-size: 28px; }}
    p {{ margin: 0 0 14px; color: var(--muted); }}
    code {{
      background: #eef3f8;
      border-radius: 6px;
      padding: 2px 6px;
      color: var(--text);
      overflow-wrap: anywhere;
    }}
    a {{
      color: var(--accent);
      text-decoration: none;
      font-weight: 600;
    }}
  </style>
</head>
<body>
  <main>
    <h1>Attachment not included in the published Pages copy</h1>
    <p>The public website keeps the browsing experience lightweight and does not publish the attachment payload directly.</p>
    <p>The full forum archive, including attachments, is available from the release packages.</p>
    <p><a id="release-link" href="{html.escape(release_url, quote=True)}">Go to releases and download the full archive</a></p>
    <p>The missing file name is: <code id="file-name">attachment</code></p>
    <p><a href="javascript:history.back()">Go back</a></p>
  </main>
  <script>
    const params = new URLSearchParams(window.location.search);
    const file = params.get("file");
    if (file) document.getElementById("file-name").textContent = file;
  </script>
</body>
</html>
"""


def rewrite_attachment_links_to_notice(site_root: Path) -> int:
    pattern = re.compile(
        r'href="(?P<local>\.\./attachments/(?P<topic>[^"/]+)/(?P<file>[^"]+))"(?P<attrs>[^>]*?)data-local-attachment="1"'
    )
    rewritten = 0
    for html_path in site_root.rglob("*.html"):
        text = html_path.read_text(encoding="utf-8")
        new_text, count = pattern.subn(
            lambda m: f'href="../attachment-archive.html?topic={m.group("topic")}&file={m.group("file")}" data-archive-only="1"',
            text,
        )
        if count:
            html_path.write_text(new_text, encoding="utf-8")
            rewritten += count
    return rewritten


def main() -> None:
    args = parse_args()
    site_root = Path(args.site_root).resolve()
    skip_list = Path(args.skip_list).resolve()

    patterns = load_patterns(skip_list)
    removed: list[str] = []

    for pattern in patterns:
        for matched in site_root.glob(pattern):
            if not matched.exists():
                continue
            if not inside_root(site_root, matched):
                raise RuntimeError(f"Refusing to remove path outside site root: {matched}")
            removed.append(matched.relative_to(site_root).as_posix())
            remove_path(matched)

    if removed:
        for item in sorted(set(removed)):
            print(f"removed: {item}")
    else:
        print("removed: nothing")

    archive_notice = site_root / "attachment-archive.html"
    archive_notice.write_text(build_archive_notice_html(args.release_url), encoding="utf-8")

    rewritten = rewrite_attachment_links_to_notice(site_root)
    print(f"rewritten-links: {rewritten}")


if __name__ == "__main__":
    main()
