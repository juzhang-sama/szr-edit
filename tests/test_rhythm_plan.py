import importlib.util
import json
from copy import deepcopy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _load_validator():
    path = ROOT / "scripts" / "验证工件.py"
    spec = importlib.util.spec_from_file_location("editorial_rhythm_validator", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _fixture() -> dict:
    return json.loads((ROOT / "tests" / "fixtures" / "品牌故事节奏样例.json").read_text(encoding="utf-8"))


def test_explainable_rhythm_fixture_is_valid() -> None:
    validator = _load_validator()
    data = _fixture()

    assert validator.validate_artifact("节奏方案", data) == []
    for decision in data["decisions"]:
        assert decision["reason"]
        assert "rejected_alternatives" in decision
        assert decision["source_window"][1] <= decision["asset_duration_seconds"]


def test_transition_handles_do_not_count_as_effective_dwell() -> None:
    validator = _load_validator()
    data = _fixture()
    data["decisions"][0]["effective_dwell_seconds"] = 3.2

    errors = validator.validate_artifact("节奏方案", data)

    assert any("effective_dwell_seconds" in error for error in errors)


def test_short_gap_keeps_main_state_in_same_visual_chapter() -> None:
    validator = _load_validator()
    data = _fixture()
    data["decisions"][1]["main_state"] = "fullscreen"

    errors = validator.validate_artifact("节奏方案", data)

    assert any("short gap" in error for error in errors)


def test_brand_evidence_may_hide_pip() -> None:
    validator = _load_validator()
    data = _fixture()
    brand = data["decisions"][2]
    assert brand["layout"] == "brand_evidence"
    assert brand["main_state"] == "hidden"
    assert validator.validate_artifact("节奏方案", data) == []


def test_visual_change_budget_is_warning_not_quota() -> None:
    validator = _load_validator()
    data = deepcopy(_fixture())
    data["visual_change_budget_per_minute"] = [18, 24]

    assert validator.validate_artifact("节奏方案", data) == []
    assert any("under budget" in warning for warning in validator.rhythm_warnings(data))


def test_rhythm_requires_hook_role_display_copy_and_independent_pip_timings() -> None:
    validator = _load_validator()
    data = _fixture()
    data.pop("hook_plan")
    for decision in data["decisions"]:
        for field in ("role", "display_copy", "transition_type", "pip_enter_seconds", "pip_exit_seconds"):
            decision.pop(field)

    errors = validator.validate_artifact("节奏方案", data)

    for field in ("hook_plan", "role", "display_copy", "transition_type", "pip_enter_seconds", "pip_exit_seconds"):
        assert any(field in error for error in errors), field


def test_hook_must_start_at_zero_and_finish_within_three_seconds() -> None:
    validator = _load_validator()
    data = _fixture()
    data["hook_plan"] = {
        "window": [0.5, 3.5],
        "strategy": "speaker_first",
        "visual_change_required": False,
        "first_visual_change_seconds": 3,
        "reason": "开场由主讲人建立问题",
    }

    errors = validator.validate_artifact("节奏方案", data)

    assert any("hook_plan.window" in error for error in errors)


def test_required_hook_visual_change_matches_first_rendered_change() -> None:
    validator = _load_validator()
    data = _fixture()
    data["hook_plan"] = {
        "window": [0, 3],
        "strategy": "insert_first",
        "visual_change_required": True,
        "first_visual_change_seconds": 0,
        "reason": "立即用素材制造钩子",
    }

    errors = validator.validate_artifact("节奏方案", data)

    assert any("first rendered visual change" in error for error in errors)


def test_role_specific_minimum_dwell_is_enforced() -> None:
    validator = _load_validator()
    data = _fixture()
    data["hook_plan"] = {
        "window": [0, 3],
        "strategy": "speaker_first",
        "visual_change_required": False,
        "first_visual_change_seconds": 3,
        "reason": "主讲人开场",
    }
    decision = data["decisions"][0]
    decision.update({
        "role": "full_explanation",
        "display_copy": "解释康复过程",
        "transition_type": "crossfade",
        "pip_enter_seconds": 0.7,
        "pip_exit_seconds": 0.6,
        "effective_dwell_seconds": 1.5,
    })

    errors = validator.validate_artifact("节奏方案", data)

    assert any("minimum dwell" in error for error in errors)


def test_windows_must_be_ordered_and_stay_inside_project_duration() -> None:
    validator = _load_validator()
    data = _fixture()
    data["decisions"][0]["timeline_window"] = [12, 10]
    data["decisions"][1]["render_window"] = [61, 62]

    errors = validator.validate_artifact("节奏方案", data)

    assert any("timeline_window" in error and "project duration" in error for error in errors)
    assert any("render_window" in error and "project duration" in error for error in errors)


def test_decisions_are_chronological_for_deterministic_layering() -> None:
    validator = _load_validator()
    data = _fixture()
    data["decisions"][0], data["decisions"][1] = data["decisions"][1], data["decisions"][0]

    errors = validator.validate_artifact("节奏方案", data)

    assert any("ordered by render start" in error for error in errors)


def test_title_first_hook_requires_non_empty_title() -> None:
    validator = _load_validator()
    data = _fixture()
    data["hook_plan"].update({"strategy": "title_first", "title": ""})

    errors = validator.validate_artifact("节奏方案", data)

    assert any("title_first" in error and "title" in error for error in errors)


def test_effective_timeline_must_stay_inside_matched_speech_window() -> None:
    validator = _load_validator()
    data = _fixture()
    data["decisions"][0]["speech_window"] = [10, 11]

    errors = validator.validate_artifact("节奏方案", data)

    assert any("inside speech_window" in error for error in errors)


def test_role_copy_contract_is_enforced() -> None:
    validator = _load_validator()
    data = _fixture()
    visual = data["decisions"][0]
    visual["display_copy"] = "不应出现的解释"
    titled = data["decisions"][1]
    titled.update({"role": "short_title", "title": ""})

    errors = validator.validate_artifact("节奏方案", data)

    assert any("visual_only" in error for error in errors)
    assert any("short_title" in error for error in errors)
