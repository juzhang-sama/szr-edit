import importlib.util
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def _load_script(filename: str, module_name: str):
    path = ROOT / "scripts" / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_builds_version_locked_props_and_stages_read_only_assets(tmp_path: Path) -> None:
    builder = _load_script("构建Remotion参数.py", "editorial_props_builder")
    anchor = tmp_path / "anchor.mp4"
    insert = tmp_path / "insert.jpg"
    anchor.write_bytes(b"anchor")
    insert.write_bytes(b"insert")
    public = tmp_path / "public"

    contract = {
        "preset": "brand_story",
        "execution_mode": "precision",
        "anchor_policy": "protect_complete",
        "local_assets_first": True,
        "ai_policy": "explicit_approval",
        "caption_style": {"font_family": "SimHei", "font_size": 28, "max_chars_per_line": 14, "max_lines": 2,
                          "bottom_margin": 92, "background_color": "#111111", "text_color": "#ffffff",
                          "highlight_color": "#f4c95d"},
        "target": {"width": 720, "height": 1280, "fps": 30},
    }
    catalog = {
        "assets": [
            {
                "asset_id": "insert-1",
                "path": str(insert),
                "media_type": "image",
                "width": 640,
                "height": 360,
                "brand_evidence": False,
                "allow_occlusion": True,
            }
        ]
    }
    rhythm = {
        "duration_seconds": 5,
        "hook_plan": {"window": [0, 3], "strategy": "speaker_first", "visual_change_required": True,
                      "first_visual_change_seconds": 0.5, "reason": "主讲人开场后切入说明"},
        "decisions": [
            {
                "asset_id": "insert-1",
                "asset_duration_seconds": 5,
                "speech_window": [0.5, 4.5],
                "source_window": [0, 3],
                "timeline_window": [1, 4],
                "render_window": [0.5, 4.5],
                "effective_dwell_seconds": 3,
                "transition_seconds": 0.5,
                "transition_type": "crossfade",
                "pip_enter_seconds": 0.7,
                "pip_exit_seconds": 0.6,
                "visual_chapter": "demo",
                "role": "full_explanation",
                "layout": "landscape",
                "main_state": "pip_left",
                "reason": "直接解释",
                "display_copy": "说明",
                "rejected_alternatives": [],
                "title": "说明",
            }
        ],
    }
    captions = [{"text": " 示例", "startMs": 0, "endMs": 1000, "timestampMs": 0, "confidence": 1}]
    versions = {"contract": {"version": "1", "sha256": "a" * 64}, "rhythm": {"version": "2", "sha256": "b" * 64}}

    props = builder.build_props(
        contract=contract,
        asset_catalog=catalog,
        rhythm_plan=rhythm,
        captions=captions,
        anchor_path=anchor,
        public_dir=public,
        input_versions=versions,
    )

    assert props["durationSeconds"] == 5
    assert props["anchor"]["src"] == "anchor-main.mp4"
    assert props["inserts"][0]["src"] == "insert-1.jpg"
    assert props["inserts"][0]["sourceInSeconds"] == 0
    assert props["inserts"][0]["holdLastFrames"] == 30
    assert props["inputVersions"] == versions
    assert (public / "anchor-main.mp4").read_bytes() == b"anchor"
    assert (public / "insert-1.jpg").read_bytes() == b"insert"
    assert anchor.read_bytes() == b"anchor"
    assert insert.read_bytes() == b"insert"


def test_rejects_invalid_unapproved_rhythm_plan(tmp_path: Path) -> None:
    builder = _load_script("构建Remotion参数.py", "editorial_props_invalid")
    anchor = tmp_path / "anchor.mp4"
    anchor.write_bytes(b"anchor")

    try:
        builder.build_props(
            contract={},
            asset_catalog={"assets": []},
            rhythm_plan={"duration_seconds": 1, "decisions": []},
            captions=[],
            anchor_path=anchor,
            public_dir=tmp_path / "public",
            input_versions={},
        )
    except ValueError as exc:
        assert "工作流契约" in str(exc)
    else:
        raise AssertionError("invalid contract must be rejected")


def test_brand_evidence_cannot_be_occluded_by_pip_or_explanation(tmp_path: Path) -> None:
    builder = _load_script("构建Remotion参数.py", "editorial_props_brand_safety")
    anchor = tmp_path / "anchor.mp4"
    brand = tmp_path / "brand.jpg"
    anchor.write_bytes(b"anchor")
    brand.write_bytes(b"brand")
    contract = {
        "preset": "brand_story", "execution_mode": "precision", "anchor_policy": "protect_complete",
        "local_assets_first": True, "ai_policy": "explicit_approval",
        "target": {"width": 720, "height": 1280, "fps": 30},
        "caption_style": {"font_family": "SimHei", "font_size": 28, "max_chars_per_line": 14, "max_lines": 2,
                          "bottom_margin": 92, "background_color": "rgba(24,22,19,0.82)", "text_color": "#ffffff",
                          "highlight_color": "#f4c95d"},
    }
    catalog = {"assets": [{"asset_id": "brand", "path": str(brand), "media_type": "image", "width": 640,
                             "height": 360, "brand_evidence": True, "allow_occlusion": False}]}
    rhythm = {
        "duration_seconds": 3,
        "hook_plan": {"window": [0, 3], "strategy": "insert_first", "visual_change_required": True,
                      "first_visual_change_seconds": 0, "reason": "品牌证据开场"},
        "decisions": [{"asset_id": "brand", "asset_duration_seconds": 3, "speech_window": [0, 3],
                       "source_window": [0, 3], "timeline_window": [0.5, 2.5], "render_window": [0, 3],
                       "effective_dwell_seconds": 2, "transition_seconds": 0.5, "visual_chapter": "brand",
                       "layout": "brand_evidence", "main_state": "pip_left", "reason": "真实门头",
                       "display_copy": "品牌门店", "role": "brand_evidence", "transition_type": "crossfade",
                       "pip_enter_seconds": 0.7, "pip_exit_seconds": 0.6, "rejected_alternatives": []}]}

    with pytest.raises(ValueError, match="品牌证据"):
        builder.build_props(contract=contract, asset_catalog=catalog, rhythm_plan=rhythm, captions=[],
                            anchor_path=anchor, public_dir=tmp_path / "public", input_versions={})

    decision = rhythm["decisions"][0]
    decision.update({"main_state": "hidden", "display_copy": "", "role": "visual_only"})
    with pytest.raises(ValueError, match="职责"):
        builder.build_props(contract=contract, asset_catalog=catalog, rhythm_plan=rhythm, captions=[],
                            anchor_path=anchor, public_dir=tmp_path / "public", input_versions={})


def test_viewer_copy_and_continuity_fields_are_preserved(tmp_path: Path) -> None:
    builder = _load_script("构建Remotion参数.py", "editorial_props_v11")
    anchor = tmp_path / "anchor.mp4"
    insert = tmp_path / "insert.jpg"
    anchor.write_bytes(b"anchor")
    insert.write_bytes(b"insert")
    contract = {
        "preset": "general_talking_head", "execution_mode": "precision", "anchor_policy": "protect_complete",
        "local_assets_first": True, "ai_policy": "explicit_approval", "target": {"width": 720, "height": 1280, "fps": 30},
        "caption_style": {"font_family": "SimHei", "font_size": 28, "max_chars_per_line": 14, "max_lines": 2,
                          "bottom_margin": 92, "background_color": "#111111", "text_color": "#ffffff",
                          "highlight_color": "#f4c95d"},
    }
    catalog = {"assets": [{"asset_id": "insert", "path": str(insert), "media_type": "image", "width": 320,
                             "height": 180, "brand_evidence": False, "allow_occlusion": True}]}
    rhythm = {
        "duration_seconds": 4,
        "hook_plan": {"window": [0, 3], "strategy": "insert_first", "visual_change_required": True,
                      "first_visual_change_seconds": 0, "reason": "贴片立即建立语义"},
        "decisions": [{"asset_id": "insert", "asset_duration_seconds": 4, "speech_window": [0, 4],
                       "source_window": [0, 4], "timeline_window": [0.5, 3.5], "render_window": [0, 4],
                       "effective_dwell_seconds": 3, "transition_seconds": 0.5, "visual_chapter": "chapter",
                       "layout": "landscape", "main_state": "pip_left", "reason": "内部选择理由",
                       "display_copy": "给观众看的解释", "role": "full_explanation", "transition_type": "crossfade",
                       "pip_enter_seconds": 0.7, "pip_exit_seconds": 0.6, "rejected_alternatives": []}]}

    props = builder.build_props(contract=contract, asset_catalog=catalog, rhythm_plan=rhythm, captions=[],
                                anchor_path=anchor, public_dir=tmp_path / "public", input_versions={})

    assert props["inserts"][0]["explanation"] == "给观众看的解释"
    assert props["inserts"][0]["editorialReason"] == "内部选择理由"
    assert props["inserts"][0]["visualChapter"] == "chapter"
    assert props["inserts"][0]["pipEnterSeconds"] == 0.7
    assert props["inserts"][0]["pipExitSeconds"] == 0.6
    assert props["captionStyle"]["maxCharsPerLine"] == 14


def test_caption_overflow_is_rejected_before_render(tmp_path: Path) -> None:
    builder = _load_script("构建Remotion参数.py", "editorial_props_caption_limit")
    anchor = tmp_path / "anchor.mp4"
    anchor.write_bytes(b"anchor")
    contract = {
        "preset": "general_talking_head", "execution_mode": "precision", "anchor_policy": "protect_complete",
        "local_assets_first": True, "ai_policy": "explicit_approval", "target": {"width": 720, "height": 1280, "fps": 30},
        "caption_style": {"font_family": "SimHei", "font_size": 28, "max_chars_per_line": 6, "max_lines": 1,
                          "bottom_margin": 92, "background_color": "#111111", "text_color": "#ffffff",
                          "highlight_color": "#f4c95d"},
    }
    rhythm = {
        "duration_seconds": 3,
        "hook_plan": {"window": [0, 3], "strategy": "speaker_first", "visual_change_required": False,
                      "first_visual_change_seconds": 3, "reason": "主讲人开场"},
        "decisions": [],
    }

    with pytest.raises(ValueError, match="字幕 0 超过"):
        builder.build_props(
            contract=contract, asset_catalog={"assets": []}, rhythm_plan=rhythm,
            captions=[{"text": "这是一条明显过长的字幕", "startMs": 0, "endMs": 1000, "timestampMs": 0, "confidence": 1}],
            anchor_path=anchor, public_dir=tmp_path / "public", input_versions={},
        )


@pytest.mark.parametrize(
    "captions, message",
    [
        ([{"text": "1234567\n1", "startMs": 0, "endMs": 1000, "timestampMs": 0, "confidence": 1}], "单行"),
        ([{"text": "1\n2\n3", "startMs": 0, "endMs": 1000, "timestampMs": 0, "confidence": 1}], "行数"),
        ([{"text": "时间倒置", "startMs": 1000, "endMs": 500, "timestampMs": 1000, "confidence": 1}], "时间"),
        ([
            {"text": "第一条", "startMs": 0, "endMs": 1200, "timestampMs": 0, "confidence": 1},
            {"text": "第二条", "startMs": 1000, "endMs": 1800, "timestampMs": 1000, "confidence": 1},
        ], "重叠"),
        ([{"text": "超出视频", "startMs": 2500, "endMs": 3500, "timestampMs": 2500, "confidence": 1}], "总时长"),
    ],
)
def test_caption_lines_and_timing_are_strictly_validated(tmp_path: Path, captions: list[dict], message: str) -> None:
    builder = _load_script("构建Remotion参数.py", f"caption_strict_{message}")
    anchor = tmp_path / "anchor.mp4"
    anchor.write_bytes(b"anchor")
    contract = {
        "preset": "general", "execution_mode": "precision", "anchor_policy": "protect_complete",
        "local_assets_first": True, "ai_policy": "explicit_approval", "target": {"width": 720, "height": 1280, "fps": 30},
        "caption_style": {"font_family": "SimHei", "font_size": 28, "max_chars_per_line": 6, "max_lines": 2,
                          "bottom_margin": 92, "background_color": "#111111", "text_color": "#ffffff",
                          "highlight_color": "#f4c95d"},
    }
    rhythm = {"duration_seconds": 3, "hook_plan": {"window": [0, 3], "strategy": "speaker_first",
              "visual_change_required": False, "first_visual_change_seconds": 3, "reason": "开场"}, "decisions": []}

    with pytest.raises(ValueError, match=message):
        builder.build_props(contract=contract, asset_catalog={"assets": []}, rhythm_plan=rhythm, captions=captions,
                            anchor_path=anchor, public_dir=tmp_path / "public", input_versions={})


def test_caption_safe_area_is_derived_and_impossible_contract_is_rejected(tmp_path: Path) -> None:
    builder = _load_script("构建Remotion参数.py", "caption_geometry")
    anchor = tmp_path / "anchor.mp4"
    anchor.write_bytes(b"anchor")
    base_style = {"font_family": "SimHei", "font_size": 28, "max_chars_per_line": 14, "max_lines": 2,
                  "bottom_margin": 92, "background_color": "#111111", "text_color": "#ffffff",
                  "highlight_color": "#f4c95d"}
    contract = {"preset": "general", "execution_mode": "precision", "anchor_policy": "protect_complete",
                "local_assets_first": True, "ai_policy": "explicit_approval",
                "target": {"width": 720, "height": 1280, "fps": 30}, "caption_style": base_style}
    rhythm = {"duration_seconds": 3, "hook_plan": {"window": [0, 3], "strategy": "speaker_first",
              "visual_change_required": False, "first_visual_change_seconds": 3, "reason": "开场"}, "decisions": []}

    props = builder.build_props(contract=contract, asset_catalog={"assets": []}, rhythm_plan=rhythm, captions=[],
                                anchor_path=anchor, public_dir=tmp_path / "public", input_versions={})
    assert props["captionStyle"]["safeAreaHeight"] > base_style["bottom_margin"]

    tiny = {**contract, "target": {"width": 320, "height": 320, "fps": 30},
            "caption_style": {**base_style, "font_size": 64, "max_lines": 3, "bottom_margin": 48}}
    with pytest.raises(ValueError, match="字幕安全区"):
        builder.build_props(contract=tiny, asset_catalog={"assets": []}, rhythm_plan=rhythm, captions=[],
                            anchor_path=anchor, public_dir=tmp_path / "public-2", input_versions={})

    too_wide = {**contract, "caption_style": {**base_style, "font_size": 64, "max_chars_per_line": 30}}
    with pytest.raises(ValueError, match="字幕单行"):
        builder.build_props(contract=too_wide, asset_catalog={"assets": []}, rhythm_plan=rhythm, captions=[],
                            anchor_path=anchor, public_dir=tmp_path / "public-3", input_versions={})
