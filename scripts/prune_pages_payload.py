#!/usr/bin/env python3

from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--site-root", required=True)
    parser.add_argument("--skip-list", required=True)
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


if __name__ == "__main__":
    main()
