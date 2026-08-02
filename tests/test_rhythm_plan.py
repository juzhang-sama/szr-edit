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

