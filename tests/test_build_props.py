import importlib.util
from pathlib import Path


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
                "visual_chapter": "demo",
                "layout": "landscape",
                "main_state": "pip_left",
                "reason": "直接解释",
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

