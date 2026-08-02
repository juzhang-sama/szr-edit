from __future__ import annotations

import argparse
import shutil
from datetime import datetime, timezone
from pathlib import Path


EXCLUDED_DIRS = {
    "node_modules", "__pycache__", ".pytest_cache", ".git", "renders", "cache",
    "dist-tests", ".remotion", ".venv",
}
EXCLUDED_NAMES = {".env", ".env.local"}
EXCLUDED_SUFFIXES = {".mp4", ".mov", ".mkv", ".avi", ".wav", ".mp3", ".flac"}


def _included_files(source: Path) -> list[Path]:
    files: list[Path] = []
    for path in source.rglob("*"):
        relative = path.relative_to(source)
        if any(part in EXCLUDED_DIRS for part in relative.parts):
            continue
        if path.is_file() and path.name not in EXCLUDED_NAMES and path.suffix.lower() not in EXCLUDED_SUFFIXES:
            files.append(relative)
    return sorted(files, key=lambda item: item.as_posix())


def install_skill(
    source: str | Path,
    target: str | Path,
    *,
    dry_run: bool = False,
    force: bool = False,
    timestamp: str | None = None,
) -> dict:
    source_path = Path(source).resolve()
    target_path = Path(target).resolve()
    if not (source_path / "SKILL.md").is_file():
        raise FileNotFoundError(f"Skill source is missing SKILL.md: {source_path}")

    files = _included_files(source_path)
    report = {
        "status": "dry_run" if dry_run else "installed",
        "source": str(source_path),
        "target": str(target_path),
        "files": [path.as_posix() for path in files],
        "backup_path": None,
    }
    if dry_run:
        return report

    if target_path.exists():
        if not force:
            raise FileExistsError(f"Target already exists; use --force to back up and replace it: {target_path}")
        stamp = timestamp or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = target_path.with_name(f"{target_path.name}.backup-{stamp}")
        if backup.exists():
            raise FileExistsError(f"Backup path already exists: {backup}")
        shutil.move(str(target_path), str(backup))
        report["backup_path"] = str(backup)

    target_path.mkdir(parents=True, exist_ok=False)
    for relative in files:
        destination = target_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path / relative, destination)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="安装 SZR Edit 口播增强剪辑 Skill")
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    report = install_skill(args.source, args.target, dry_run=args.dry_run, force=args.force)
    print(f"{report['status']}: {len(report['files'])} files -> {report['target']}")
    if report["backup_path"]:
        print(f"backup: {report['backup_path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
