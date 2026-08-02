from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Callable


SENSITIVE_KEYS = {"value", "token", "secret", "api_key", "key_value"}


def _sanitize(value):
    if isinstance(value, dict):
        return {key: ("[configured]" if key.lower() in SENSITIVE_KEYS else _sanitize(item)) for key, item in value.items()}
    if isinstance(value, list):
        return [_sanitize(item) for item in value]
    return value


def _check(status: str, detail: str) -> dict[str, str]:
    return {"status": status, "detail": detail}


def diagnose(
    *,
    openmontage_path: str | Path,
    target_path: str | Path,
    which: Callable[[str], str | None] = shutil.which,
    provider_summary: dict | None = None,
) -> dict:
    repo = Path(openmontage_path).resolve()
    target = Path(target_path).resolve()
    summary = _sanitize(provider_summary or {})
    runtimes = summary.get("composition_runtimes", {})

    openmontage_ok = (repo / "AGENT_GUIDE.md").is_file() and (repo / "pipeline_defs" / "hybrid.yaml").is_file()
    node = which("node")
    ffmpeg = which("ffmpeg")
    ffprobe = which("ffprobe")
    remotion_ok = bool(node and (repo / "remotion-composer" / "package.json").is_file())
    hyperframes_ok = bool(runtimes.get("hyperframes"))
    fonts_dir = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    try:
        target.mkdir(parents=True, exist_ok=True)
        probe = target / ".openmontage-write-probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        writable = True
    except OSError:
        writable = False
    free_bytes = shutil.disk_usage(target).free if target.exists() else 0

    checks = {
        "python": _check("passed", sys.version.split()[0]),
        "openmontage": _check("passed" if openmontage_ok else "blocked", str(repo)),
        "node": _check("passed" if node else "degraded", node or "not found"),
        "remotion": _check("passed" if remotion_ok else "degraded", "available" if remotion_ok else "Node or remotion-composer missing"),
        "hyperframes": _check("passed" if hyperframes_ok else "degraded", "available" if hyperframes_ok else "not available in registry"),
        "ffmpeg": _check("passed" if ffmpeg else "blocked", ffmpeg or "not found"),
        "ffprobe": _check("passed" if ffprobe else "blocked", ffprobe or "not found"),
        "fonts": _check("passed" if fonts_dir.is_dir() else "degraded", str(fonts_dir)),
        "target_write": _check("passed" if writable else "blocked", str(target)),
        "disk": _check("passed" if free_bytes >= 2 * 1024**3 else "degraded", f"{free_bytes} bytes free"),
    }
    hard_blockers = {"python", "openmontage", "target_write"}
    if any(checks[name]["status"] == "blocked" for name in hard_blockers):
        status = "blocked"
    elif any(item["status"] != "passed" for item in checks.values()):
        status = "degraded"
    else:
        status = "passed"
    return {"status": status, "checks": checks, "provider_summary": summary}


def load_provider_summary(repo: Path) -> dict:
    sys.path.insert(0, str(repo))
    try:
        from tools.tool_registry import registry

        registry.discover()
        return registry.provider_menu_summary()
    finally:
        if sys.path and sys.path[0] == str(repo):
            sys.path.pop(0)


def main() -> int:
    parser = argparse.ArgumentParser(description="诊断 SZR Edit 口播增强剪辑环境")
    parser.add_argument("--openmontage", type=Path, required=True)
    parser.add_argument("--target", type=Path, default=Path.cwd())
    args = parser.parse_args()
    summary = load_provider_summary(args.openmontage.resolve())
    print(json.dumps(diagnose(openmontage_path=args.openmontage, target_path=args.target, provider_summary=summary), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
