import importlib.util
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def _load_qa():
    path = ROOT / "scripts" / "验收成片.py"
    spec = importlib.util.spec_from_file_location("editorial_final_qa", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _make_media(tmp_path: Path) -> tuple[Path, Path]:
    visual = tmp_path / "visual.mp4"
    anchor = tmp_path / "anchor.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=blue:s=320x480:r=30:d=1",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(visual)],
        check=True,
    )
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=320x480:r=30:d=1",
         "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=1",
         "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-c:a", "aac", "-shortest", str(anchor)],
        check=True,
    )
    return visual, anchor


def test_mux_command_maps_only_visual_and_anchor_audio(tmp_path: Path) -> None:
    qa = _load_qa()
    visual = tmp_path / "visual.mp4"
    anchor = tmp_path / "anchor.mp4"
    visual.write_bytes(b"v")
    anchor.write_bytes(b"a")
    command = qa.build_mux_command(visual_path=visual, anchor_path=anchor, output_path=tmp_path / "final.mp4")

    assert command.count("-map") == 2
    assert "0:v:0" in command
    assert "1:a:0" in command
    assert command[command.index("-c:a") + 1] == "copy"
    assert "-shortest" not in command


def test_mux_and_qa_preserve_audio_and_wait_for_human(tmp_path: Path) -> None:
    qa = _load_qa()
    visual, anchor = _make_media(tmp_path)
    final = tmp_path / "project-final.mp4"
    delivery = tmp_path / "delivery-final.mp4"

    qa.mux_original_audio(visual_path=visual, anchor_path=anchor, output_path=final)
    shutil.copy2(final, delivery)
    report = qa.run_qa(
        final_path=final,
        anchor_path=anchor,
        delivery_path=delivery,
        expected_width=320,
        expected_height=480,
        expected_fps=30,
        expected_duration_seconds=1,
        duration_tolerance_seconds=0.15,
    )

    assert report["status"] == "awaiting_human"
    assert all(check["passed"] for check in report["checks"])
    assert report["audio_stream_sha256"] == report["source_audio_stream_sha256"]
    assert report["project_sha256"] == report["delivery_sha256"]
    assert report["human_approved"] is False


def test_mux_refuses_to_overwrite_existing_output(tmp_path: Path) -> None:
    qa = _load_qa()
    output = tmp_path / "final.mp4"
    output.write_bytes(b"existing")
    with pytest.raises(FileExistsError):
        qa.build_mux_command(
            visual_path=tmp_path / "visual.mp4",
            anchor_path=tmp_path / "anchor.mp4",
            output_path=output,
        )
