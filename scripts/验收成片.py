from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator


def _resolved_file(path: Path | str, label: str) -> Path:
    resolved = Path(path).resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"{label}不存在：{resolved}")
    return resolved


def build_mux_command(
    *,
    visual_path: Path | str,
    anchor_path: Path | str,
    output_path: Path | str,
    force: bool = False,
) -> list[str]:
    output = Path(output_path).resolve()
    if output.exists() and not force:
        raise FileExistsError(f"成片输出已存在：{output}")
    visual = _resolved_file(visual_path, "视觉母版")
    anchor = _resolved_file(anchor_path, "主素材")
    return [
        "ffmpeg",
        "-hide_banner",
        "-v",
        "error",
        "-i",
        str(visual),
        "-i",
        str(anchor),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        "copy",
        "-map_metadata",
        "-1",
        "-movflags",
        "+faststart",
        "-y" if force else "-n",
        str(output),
    ]


def mux_original_audio(**kwargs: Any) -> Path:
    output = Path(kwargs["output_path"]).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    command = build_mux_command(**kwargs)
    subprocess.run(command, check=True)
    return output


def _probe(path: Path) -> dict[str, Any]:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(path),
        ],
        check=True,
        text=True,
        encoding="utf-8",
        capture_output=True,
    )
    return json.loads(result.stdout)


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _audio_stream_sha256(path: Path) -> str:
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-c", "copy", "-f", "hash", "-hash", "sha256", "pipe:1"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    match = re.search(r"SHA256=([0-9a-fA-F]{64})", result.stdout)
    if not match:
        raise RuntimeError(f"无法读取音频码流哈希：{result.stdout!r}")
    return match.group(1).lower()


def _fps(value: str) -> float:
    numerator, denominator = value.split("/", 1)
    return float(numerator) / float(denominator)


def _black_segments(path: Path) -> list[str]:
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-v", "info", "-i", str(path), "-an", "-vf", "blackdetect=d=0.10:pix_th=0.10", "-f", "null", "-"],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return [line.strip() for line in result.stderr.splitlines() if "black_start:" in line]


def _decode_ok(path: Path) -> tuple[bool, str]:
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-v", "error", "-i", str(path), "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return result.returncode == 0, result.stderr


def _end_brightness(path: Path) -> float:
    result = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-v", "info", "-sseof", "-0.10", "-i", str(path),
            "-map", "0:v:0", "-frames:v", "1", "-vf", "signalstats,metadata=print", "-an", "-f", "null", "-",
        ],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    values = re.findall(r"lavfi\.signalstats\.YAVG=([0-9.]+)", result.stderr)
    if not values:
        raise RuntimeError("无法读取末帧亮度")
    return float(values[-1])


def _check(name: str, passed: bool, **details: Any) -> dict[str, Any]:
    return {"name": name, "passed": bool(passed), **details}


def run_qa(
    *,
    final_path: Path | str,
    anchor_path: Path | str,
    delivery_path: Path | str,
    expected_width: int,
    expected_height: int,
    expected_fps: float,
    expected_duration_seconds: float,
    duration_tolerance_seconds: float = 0.15,
    minimum_end_brightness: float = 8.0,
) -> dict[str, Any]:
    final = _resolved_file(final_path, "项目成片")
    anchor = _resolved_file(anchor_path, "主素材")
    delivery = _resolved_file(delivery_path, "交付副本")
    probe = _probe(final)
    video_streams = [stream for stream in probe["streams"] if stream.get("codec_type") == "video"]
    audio_streams = [stream for stream in probe["streams"] if stream.get("codec_type") == "audio"]
    checks: list[dict[str, Any]] = []
    checks.append(_check("stream_count", len(video_streams) == 1 and len(audio_streams) == 1, video=len(video_streams), audio=len(audio_streams)))

    video = video_streams[0] if video_streams else {}
    actual_fps = _fps(video.get("avg_frame_rate", "0/1"))
    checks.append(_check("dimensions", video.get("width") == expected_width and video.get("height") == expected_height, actual=[video.get("width"), video.get("height")], expected=[expected_width, expected_height]))
    checks.append(_check("fps", abs(actual_fps - expected_fps) < 0.01, actual=actual_fps, expected=expected_fps))
    duration = float(probe["format"].get("duration", 0))
    checks.append(_check("duration", abs(duration - expected_duration_seconds) <= duration_tolerance_seconds, actual=duration, expected=expected_duration_seconds, tolerance=duration_tolerance_seconds))

    black_segments = _black_segments(final)
    checks.append(_check("blackdetect", not black_segments, segments=black_segments))
    decode_ok, decode_error = _decode_ok(final)
    checks.append(_check("full_decode", decode_ok, error=decode_error))
    try:
        end_brightness = _end_brightness(final)
        checks.append(_check("end_brightness", end_brightness >= minimum_end_brightness, actual=end_brightness, minimum=minimum_end_brightness))
    except RuntimeError as exc:
        end_brightness = None
        checks.append(_check("end_brightness", False, error=str(exc)))

    source_audio_hash = _audio_stream_sha256(anchor)
    final_audio_hash = _audio_stream_sha256(final)
    checks.append(_check("audio_stream_hash", final_audio_hash == source_audio_hash))
    project_hash = _file_sha256(final)
    delivery_hash = _file_sha256(delivery)
    checks.append(_check("delivery_copy_hash", project_hash == delivery_hash))
    technical_passed = all(item["passed"] for item in checks)
    return {
        "status": "awaiting_human" if technical_passed else "failed",
        "human_approved": False,
        "output_path": str(final),
        "delivery_path": str(delivery),
        "checks": checks,
        "source_audio_stream_sha256": source_audio_hash,
        "audio_stream_sha256": final_audio_hash,
        "project_sha256": project_hash,
        "delivery_sha256": delivery_hash,
        "end_brightness": end_brightness,
    }


@contextmanager
def _openmontage_imports(root: Path) -> Iterator[None]:
    value = str(root.resolve())
    sys.path.insert(0, value)
    try:
        yield
    finally:
        if sys.path and sys.path[0] == value:
            sys.path.pop(0)


def write_compose_checkpoint(
    *, openmontage_root: Path | str, projects_dir: Path | str, project_id: str, report: dict[str, Any]
) -> Path:
    output = _resolved_file(report["output_path"], "项目成片")
    media = _probe(output)
    video = next((stream for stream in media["streams"] if stream.get("codec_type") == "video"), {})
    audio = next((stream for stream in media["streams"] if stream.get("codec_type") == "audio"), {})
    duration = float(media["format"].get("duration", 0))
    failures = [item["name"] for item in report.get("checks", []) if not item.get("passed")]
    render_report = {
        "version": "1.0",
        "outputs": [
            {
                "path": str(output),
                "format": output.suffix.lstrip(".").lower(),
                "codec": video.get("codec_name", "unknown"),
                "audio_codec": audio.get("codec_name", "unknown"),
                "resolution": f"{video.get('width', 0)}x{video.get('height', 0)}",
                "fps": _fps(video.get("avg_frame_rate", "0/1")),
                "duration_seconds": duration,
                "file_size_bytes": output.stat().st_size,
            }
        ],
        "warnings": failures,
        "verification_notes": [
            f"{item['name']}: {'passed' if item.get('passed') else 'failed'}" for item in report.get("checks", [])
        ],
        "render_grammar": "presenter",
        "metadata": {"qa_report": report, "human_review_required": True},
    }
    with _openmontage_imports(Path(openmontage_root)):
        from lib.checkpoint import write_checkpoint

        return write_checkpoint(
            Path(projects_dir),
            project_id,
            "compose",
            "awaiting_human" if report["status"] == "awaiting_human" else "failed",
            {"render_report": render_report},
            pipeline_type="hybrid",
            human_approval_required=True,
            human_approved=False,
            metadata={"gate": "final_human_viewing"},
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="合流主素材原音轨并执行成片技术验收。")
    parser.add_argument("--visual", type=Path, required=True)
    parser.add_argument("--anchor", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--delivery", type=Path, required=True)
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--height", type=int, required=True)
    parser.add_argument("--fps", type=float, required=True)
    parser.add_argument("--duration", type=float, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    mux_original_audio(visual_path=args.visual, anchor_path=args.anchor, output_path=args.output, force=args.force)
    report = run_qa(
        final_path=args.output,
        anchor_path=args.anchor,
        delivery_path=args.delivery,
        expected_width=args.width,
        expected_height=args.height,
        expected_fps=args.fps,
        expected_duration_seconds=args.duration,
    )
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if report["status"] == "awaiting_human" else 1


if __name__ == "__main__":
    raise SystemExit(main())
