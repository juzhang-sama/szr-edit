import importlib.util
import json
import subprocess
from pathlib import Path

from PIL import Image


SKILL_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SKILL_ROOT.parents[1]


def _load_script(filename: str, module_name: str):
    path = SKILL_ROOT / "scripts" / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _solid_video(path: Path, color: str, duration: int = 5) -> None:
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s=720x1280:r=30:d={duration}",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)],
        check=True,
    )


def _solid_image(path: Path, color: str, size: str) -> None:
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s={size}",
         "-frames:v", "1", "-update", "1", str(path)],
        check=True,
    )


def _magenta_pixels(video: Path, timestamp: float, still: Path) -> int:
    subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(timestamp), "-i", str(video), "-frames:v", "1", str(still)],
        check=True,
    )
    image = Image.open(still).convert("RGB")
    return sum(1 for red, green, blue in image.get_flattened_data() if red > 220 and blue > 220 and green < 45)


def test_brand_evidence_blocks_pip_until_its_render_window_has_finished(tmp_path: Path) -> None:
    builder = _load_script("构建Remotion参数.py", "visual_regression_builder")
    renderer = _load_script("渲染预览.py", "visual_regression_renderer")
    anchor = tmp_path / "anchor.mp4"
    brand = tmp_path / "brand.png"
    insert = tmp_path / "insert.png"
    _solid_video(anchor, "0xFF00FF")
    _solid_image(brand, "0x16A34A", "720x900")
    _solid_image(insert, "0x2563EB", "640x360")
    contract = {
        "preset": "brand_story", "execution_mode": "precision", "anchor_policy": "protect_complete",
        "local_assets_first": True, "ai_policy": "explicit_approval", "target": {"width": 720, "height": 1280, "fps": 30},
        "caption_style": {"font_family": "SimHei", "font_size": 28, "max_chars_per_line": 14, "max_lines": 2,
                          "bottom_margin": 92, "background_color": "#111111", "text_color": "#ffffff",
                          "highlight_color": "#f4c95d"},
    }
    rhythm = {
        "duration_seconds": 5,
        "hook_plan": {"window": [0, 3], "strategy": "insert_first", "visual_change_required": True,
                      "first_visual_change_seconds": 0, "reason": "品牌证据开场"},
        "decisions": [
            {"asset_id": "brand", "asset_duration_seconds": 5, "speech_window": [0, 2.5], "source_window": [0, 2.5],
             "timeline_window": [0, 2.5], "render_window": [0, 2.5], "effective_dwell_seconds": 2.5,
             "transition_seconds": 0, "transition_type": "crossfade", "pip_enter_seconds": 0.5,
             "pip_exit_seconds": 0.5, "visual_chapter": "brand", "role": "brand_evidence",
             "layout": "brand_evidence", "main_state": "hidden", "reason": "真实品牌证据", "display_copy": "",
             "rejected_alternatives": []},
            {"asset_id": "next", "asset_duration_seconds": 5, "speech_window": [2.5, 4.5], "source_window": [0, 3],
             "timeline_window": [2.5, 4.5], "render_window": [2, 5], "effective_dwell_seconds": 2,
             "transition_seconds": 0.5, "transition_type": "crossfade", "pip_enter_seconds": 0.5,
             "pip_exit_seconds": 0.5, "visual_chapter": "next", "role": "visual_only",
             "layout": "landscape", "main_state": "pip_left", "reason": "后续解释", "display_copy": "",
             "rejected_alternatives": []},
        ],
    }
    catalog = {"assets": [
        {"asset_id": "brand", "path": str(brand), "media_type": "image", "width": 720, "height": 900,
         "brand_evidence": True, "allow_occlusion": False},
        {"asset_id": "next", "path": str(insert), "media_type": "image", "width": 640, "height": 360,
         "brand_evidence": False, "allow_occlusion": True},
    ]}
    public = tmp_path / "public"
    props = builder.build_props(contract=contract, asset_catalog=catalog, rhythm_plan=rhythm, captions=[],
                                anchor_path=anchor, public_dir=public, input_versions={})
    props_path = tmp_path / "props.json"
    props_path.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    browser = REPO_ROOT / "remotion-composer" / "node_modules" / ".remotion" / "chrome-headless-shell" / "win64" / "chrome-headless-shell-win64" / "chrome-headless-shell.exe"
    output = tmp_path / "brand-protection.mp4"
    renderer.render_preview(template_dir=SKILL_ROOT / "remotion-template", props_path=props_path, output_path=output,
                            full_render=True, browser_executable=browser, public_dir=public)

    assert _magenta_pixels(output, 2.25, tmp_path / "during-brand.png") == 0
    assert _magenta_pixels(output, 2.75, tmp_path / "after-brand.png") > 1000


def test_fade_through_anchor_reaches_a_clean_anchor_midpoint(tmp_path: Path) -> None:
    builder = _load_script("构建Remotion参数.py", "fade_through_builder")
    renderer = _load_script("渲染预览.py", "fade_through_renderer")
    anchor = tmp_path / "anchor.mp4"
    first = tmp_path / "first.png"
    second = tmp_path / "second.png"
    _solid_video(anchor, "0xFF00FF")
    _solid_image(first, "0x16A34A", "720x900")
    _solid_image(second, "0x2563EB", "720x900")
    contract = {
        "preset": "general", "execution_mode": "precision", "anchor_policy": "protect_complete",
        "local_assets_first": True, "ai_policy": "explicit_approval", "target": {"width": 720, "height": 1280, "fps": 30},
        "caption_style": {"font_family": "SimHei", "font_size": 28, "max_chars_per_line": 14, "max_lines": 2,
                          "bottom_margin": 92, "background_color": "#111111", "text_color": "#ffffff",
                          "highlight_color": "#f4c95d"},
    }
    rhythm = {
        "duration_seconds": 5,
        "hook_plan": {"window": [0, 3], "strategy": "insert_first", "visual_change_required": True,
                      "first_visual_change_seconds": 0, "reason": "素材开场"},
        "decisions": [
            {"asset_id": "first", "asset_duration_seconds": 5, "speech_window": [0, 2.5], "source_window": [0, 3],
             "timeline_window": [0, 2.5], "render_window": [0, 3], "effective_dwell_seconds": 2.5,
             "transition_seconds": 0, "transition_type": "crossfade", "pip_enter_seconds": 0.5,
             "pip_exit_seconds": 0.5, "visual_chapter": "first", "role": "visual_only", "layout": "landscape",
             "main_state": "hidden", "reason": "第一段", "display_copy": "", "rejected_alternatives": []},
            {"asset_id": "second", "asset_duration_seconds": 5, "speech_window": [2.5, 4.5], "source_window": [0, 3],
             "timeline_window": [2.5, 4.5], "render_window": [2, 5], "effective_dwell_seconds": 2,
             "transition_seconds": 0.5, "transition_type": "fade_through_anchor", "pip_enter_seconds": 0.5,
             "pip_exit_seconds": 0.5, "visual_chapter": "second", "role": "visual_only", "layout": "landscape",
             "main_state": "hidden", "reason": "第二段", "display_copy": "", "rejected_alternatives": []},
        ],
    }
    catalog = {"assets": [
        {"asset_id": "first", "path": str(first), "media_type": "image", "width": 720, "height": 900,
         "brand_evidence": False, "allow_occlusion": True},
        {"asset_id": "second", "path": str(second), "media_type": "image", "width": 720, "height": 900,
         "brand_evidence": False, "allow_occlusion": True},
    ]}
    public = tmp_path / "public"
    props = builder.build_props(contract=contract, asset_catalog=catalog, rhythm_plan=rhythm, captions=[],
                                anchor_path=anchor, public_dir=public, input_versions={})
    props_path = tmp_path / "props.json"
    props_path.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    browser = REPO_ROOT / "remotion-composer" / "node_modules" / ".remotion" / "chrome-headless-shell" / "win64" / "chrome-headless-shell-win64" / "chrome-headless-shell.exe"
    output = tmp_path / "fade-through.mp4"
    renderer.render_preview(template_dir=SKILL_ROOT / "remotion-template", props_path=props_path, output_path=output,
                            full_render=True, browser_executable=browser, public_dir=public)

    assert _magenta_pixels(output, 1.5, tmp_path / "before-fade.png") == 0
    assert _magenta_pixels(output, 2.5, tmp_path / "fade-midpoint.png") > 800_000
    assert _magenta_pixels(output, 3.5, tmp_path / "after-fade.png") == 0


def test_fullscreen_state_keeps_the_synchronized_anchor_above_insert_layout(tmp_path: Path) -> None:
    builder = _load_script("构建Remotion参数.py", "fullscreen_builder")
    renderer = _load_script("渲染预览.py", "fullscreen_renderer")
    anchor = tmp_path / "anchor.mp4"
    insert = tmp_path / "insert.png"
    _solid_video(anchor, "0xFF00FF")
    _solid_image(insert, "0x16A34A", "720x900")
    contract = {
        "preset": "general", "execution_mode": "precision", "anchor_policy": "protect_complete",
        "local_assets_first": True, "ai_policy": "explicit_approval", "target": {"width": 720, "height": 1280, "fps": 30},
        "caption_style": {"font_family": "SimHei", "font_size": 28, "max_chars_per_line": 14, "max_lines": 2,
                          "bottom_margin": 92, "background_color": "#111111", "text_color": "#ffffff",
                          "highlight_color": "#f4c95d"},
    }
    rhythm = {
        "duration_seconds": 5,
        "hook_plan": {"window": [0, 3], "strategy": "speaker_first", "visual_change_required": False,
                      "first_visual_change_seconds": 3, "reason": "主讲人开场"},
        "decisions": [
            {"asset_id": "return", "asset_duration_seconds": 5, "speech_window": [3, 5], "source_window": [0, 2],
             "timeline_window": [3, 5], "render_window": [3, 5], "effective_dwell_seconds": 2,
             "transition_seconds": 0, "transition_type": "crossfade", "pip_enter_seconds": 0.5,
             "pip_exit_seconds": 0.5, "visual_chapter": "return", "role": "visual_only", "layout": "landscape",
             "main_state": "fullscreen", "reason": "回到主讲人", "display_copy": "", "rejected_alternatives": []},
        ],
    }
    catalog = {"assets": [{"asset_id": "return", "path": str(insert), "media_type": "image", "width": 720,
                            "height": 900, "brand_evidence": False, "allow_occlusion": True}]}
    public = tmp_path / "public"
    props = builder.build_props(contract=contract, asset_catalog=catalog, rhythm_plan=rhythm, captions=[],
                                anchor_path=anchor, public_dir=public, input_versions={})
    props_path = tmp_path / "props.json"
    props_path.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    browser = REPO_ROOT / "remotion-composer" / "node_modules" / ".remotion" / "chrome-headless-shell" / "win64" / "chrome-headless-shell-win64" / "chrome-headless-shell.exe"
    output = tmp_path / "fullscreen.mp4"
    renderer.render_preview(template_dir=SKILL_ROOT / "remotion-template", props_path=props_path, output_path=output,
                            full_render=True, browser_executable=browser, public_dir=public)

    assert _magenta_pixels(output, 4, tmp_path / "fullscreen-proof.png") > 800_000
