import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _load_validator():
    path = ROOT / "scripts" / "验证工件.py"
    spec = importlib.util.spec_from_file_location("editorial_artifact_validator", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_preset(name: str) -> dict:
    return json.loads((ROOT / "presets" / name).read_text(encoding="utf-8"))


def test_presets_have_safe_defaults() -> None:
    general = _load_preset("通用口播增强.json")
    brand = _load_preset("品牌故事.json")

    assert general["execution_mode"] == "quick"
    assert brand["execution_mode"] == "precision"
    for preset in (general, brand):
        assert preset["anchor_policy"] == "protect_complete"
        assert preset["local_assets_first"] is True
        assert preset["ai_policy"] == "explicit_approval"


def test_project_contract_overrides_preferences_and_preset() -> None:
    validator = _load_validator()
    merged = validator.merge_contract(
        {"execution_mode": "quick", "pacing": "measured", "anchor_policy": "protect_complete"},
        {"pacing": "energetic", "insert_density": "balanced"},
        {"pacing": "restrained", "target": {"width": 720, "height": 1280}},
    )

    assert merged["execution_mode"] == "quick"
    assert merged["insert_density"] == "balanced"
    assert merged["pacing"] == "restrained"
    assert merged["target"] == {"width": 720, "height": 1280}


def test_preferences_cannot_weaken_hard_constraints() -> None:
    validator = _load_validator()
    merged = validator.merge_contract(
        {"anchor_policy": "protect_complete", "ai_policy": "explicit_approval"},
        {"anchor_policy": "editorial_cut", "ai_policy": "automatic"},
        {},
    )

    assert merged["anchor_policy"] == "protect_complete"
    assert merged["ai_policy"] == "explicit_approval"


def test_contract_requires_anchor_policy() -> None:
    validator = _load_validator()
    errors = validator.validate_artifact(
        "工作流契约",
        {
            "preset": "general",
            "execution_mode": "quick",
            "local_assets_first": True,
            "ai_policy": "explicit_approval",
            "target": {"width": 720, "height": 1280, "fps": 30},
        },
    )
    assert any("anchor_policy" in error for error in errors)


def test_ai_called_state_requires_approval_id() -> None:
    validator = _load_validator()
    errors = validator.validate_artifact(
        "AI缺口提案",
        {
            "proposals": [
                {
                    "gap_id": "gap-1",
                    "classification": "visual_gap",
                    "status": "called",
                    "purpose": "解释抽象概念",
                    "truth_boundary": "不代表真实人物或门店",
                    "provider": "fake",
                    "model": "fake-model",
                    "estimated_cost_usd": 0.1,
                    "duration_seconds": 3,
                    "local_alternative": "主讲人全屏",
                }
            ]
        },
    )
    assert any("approval_id" in error for error in errors)


def test_rhythm_source_window_must_stay_within_asset_duration() -> None:
    validator = _load_validator()
    errors = validator.validate_artifact(
        "节奏方案",
        {
            "duration_seconds": 10,
            "decisions": [
                {
                    "asset_id": "insert-1",
                    "asset_duration_seconds": 2,
                    "speech_window": [0, 4],
                    "source_window": [1, 3],
                    "timeline_window": [0, 2],
                    "effective_dwell_seconds": 2,
                    "transition_seconds": 0.5,
                    "layout": "landscape",
                    "main_state": "pip_left",
                    "reason": "直接解释口播",
                    "rejected_alternatives": [],
                }
            ],
        },
    )
    assert any("source_window" in error for error in errors)


def test_brand_evidence_cannot_be_marked_occludable() -> None:
    validator = _load_validator()
    errors = validator.validate_artifact(
        "素材盘点",
        {
            "assets": [
                {
                    "asset_id": "logo-wall",
                    "path": "D:/assets/logo.mp4",
                    "media_type": "video",
                    "duration_seconds": 3,
                    "width": 1080,
                    "height": 1920,
                    "brand_evidence": True,
                    "allow_occlusion": True,
                }
            ]
        },
    )
    assert any("allow_occlusion" in error for error in errors)

