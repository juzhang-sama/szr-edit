from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path
from typing import Any


def _remotion_cli(template_dir: Path) -> Path:
    suffix = ".cmd" if os.name == "nt" else ""
    cli = template_dir / "node_modules" / ".bin" / f"remotion{suffix}"
    if not cli.is_file():
        raise FileNotFoundError(f"Remotion CLI 不存在，请先在模板目录安装依赖：{cli}")
    return cli.resolve()


def build_render_command(
    *,
    template_dir: Path | str,
    props_path: Path | str,
    output_path: Path | str,
    frame_range: tuple[int, int] | None = None,
    browser_executable: Path | str | None = None,
    public_dir: Path | str | None = None,
    force: bool = False,
    full_render: bool = False,
) -> list[str]:
    template = Path(template_dir)
    props = Path(props_path)
    output = Path(output_path)
    if output.exists() and not force:
        raise FileExistsError(f"输出已存在，未启用 force：{output}")
    if frame_range is None and not full_render:
        raise ValueError("preview requires an explicit frame range; use full_render=True only after approval")
    if frame_range is not None:
        start, end = frame_range
        if start < 0 or end < start:
            raise ValueError("frame range 必须满足 0 <= start <= end")
    if not props.is_file():
        raise FileNotFoundError(f"Remotion 参数不存在：{props}")

    command = [
        str(_remotion_cli(template)),
        "render",
        str((template / "src" / "index.tsx").resolve()),
        "EditorialTalkingHead",
        str(output.resolve()),
        "--props",
        str(props.resolve()),
        "--codec",
        "h264",
        "--muted",
    ]
    if frame_range is not None:
        command.extend(["--frames", f"{frame_range[0]}-{frame_range[1]}"])
    if browser_executable is not None:
        browser = Path(browser_executable)
        if not browser.is_file():
            raise FileNotFoundError(f"浏览器可执行文件不存在：{browser}")
        command.extend(["--browser-executable", str(browser.resolve())])
    if public_dir is not None:
        public = Path(public_dir)
        if not public.is_dir():
            raise FileNotFoundError(f"Remotion public 目录不存在：{public}")
        command.extend(["--public-dir", str(public.resolve())])
    return command


def render_preview(**kwargs: Any) -> dict[str, Any]:
    template = Path(kwargs["template_dir"])
    output = Path(kwargs["output_path"])
    output.parent.mkdir(parents=True, exist_ok=True)
    command = build_render_command(**kwargs)
    try:
        completed = subprocess.run(command, cwd=template, check=True, text=True, capture_output=True)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            "Remotion 渲染失败；不会自动更换浏览器、运行时或供应商。\n"
            f"stdout:\n{exc.stdout or ''}\nstderr:\n{exc.stderr or ''}"
        ) from exc
    return {
        "status": "completed",
        "output": str(output.resolve()),
        "command": command,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="渲染静音 Remotion 区间预览。")
    parser.add_argument("--template-dir", type=Path, required=True)
    parser.add_argument("--props", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--frames", nargs=2, type=int, metavar=("START", "END"))
    parser.add_argument("--browser-executable", type=Path)
    parser.add_argument("--public-dir", type=Path)
    parser.add_argument("--full-render", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = render_preview(
        template_dir=args.template_dir,
        props_path=args.props,
        output_path=args.output,
        frame_range=tuple(args.frames) if args.frames else None,
        browser_executable=args.browser_executable,
        public_dir=args.public_dir,
        full_render=args.full_render,
        force=args.force,
    )
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
