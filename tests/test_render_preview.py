import importlib.util
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def _load_renderer():
    path = ROOT / "scripts" / "渲染预览.py"
    spec = importlib.util.spec_from_file_location("editorial_preview_renderer", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_build_render_command_is_argument_safe_and_muted(tmp_path: Path) -> None:
    renderer = _load_renderer()
    template = tmp_path / "template"
    (template / "node_modules" / ".bin").mkdir(parents=True)
    cli = template / "node_modules" / ".bin" / "remotion.cmd"
    cli.write_text("", encoding="utf-8")
    props = tmp_path / "props.json"
    props.write_text("{}", encoding="utf-8")
    output = tmp_path / "preview.mp4"
    browser = tmp_path / "chrome.exe"
    browser.write_text("", encoding="utf-8")
    public = tmp_path / "public"
    public.mkdir()

    command = renderer.build_render_command(
        template_dir=template,
        props_path=props,
        output_path=output,
        frame_range=(30, 120),
        browser_executable=browser,
        public_dir=public,
    )

    assert isinstance(command, list)
    assert command[0] == str(cli.resolve())
    assert "--muted" in command
    assert command[command.index("--frames") + 1] == "30-120"
    assert command[command.index("--browser-executable") + 1] == str(browser.resolve())
    assert command[command.index("--public-dir") + 1] == str(public.resolve())


def test_existing_output_is_not_overwritten_without_force(tmp_path: Path) -> None:
    renderer = _load_renderer()
    output = tmp_path / "preview.mp4"
    output.write_bytes(b"existing")

    with pytest.raises(FileExistsError):
        renderer.build_render_command(
            template_dir=tmp_path,
            props_path=tmp_path / "props.json",
            output_path=output,
            frame_range=(0, 30),
        )


def test_preview_requires_frame_range_unless_full_render_is_explicit(tmp_path: Path) -> None:
    renderer = _load_renderer()

    with pytest.raises(ValueError, match="frame range"):
        renderer.build_render_command(
            template_dir=tmp_path,
            props_path=tmp_path / "props.json",
            output_path=tmp_path / "preview.mp4",
        )
