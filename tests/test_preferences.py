import importlib.util
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def _load_preferences():
    path = ROOT / "scripts" / "更新个人偏好.py"
    spec = importlib.util.spec_from_file_location("editorial_preferences", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_comparison_only_writes_project_scoped_proposals(tmp_path: Path) -> None:
    preferences = _load_preferences()
    proposal_path = tmp_path / "preference_proposal.json"
    personal_path = tmp_path / "personal_preferences.json"

    proposal = preferences.propose_preferences(
        initial_preset={"pacing": "measured", "insert_density": "balanced"},
        final_contract={"pacing": "measured", "insert_density": "energetic"},
        initial_rhythm={"duration_seconds": 60, "decisions": []},
        final_rhythm={"duration_seconds": 60, "decisions": [{"transition_seconds": 0.6, "effective_dwell_seconds": 4}]},
        initial_visual={"caption_style": "plain"},
        final_visual={"caption_style": "card"},
        project_id="demo-project",
        project_type="brand_story",
    )
    preferences.write_proposal(proposal_path, proposal)

    assert proposal_path.is_file()
    assert not personal_path.exists()
    assert proposal["proposals"]
    assert {item["scope"] for item in proposal["proposals"]} == {"project_only"}
    assert all(item["status"] == "proposed" for item in proposal["proposals"])


def test_preferences_cannot_change_without_matching_approval(tmp_path: Path) -> None:
    preferences = _load_preferences()
    target = tmp_path / "personal_preferences.json"
    proposal = {
        "proposals": [
            {"rule_id": "r1", "scope": "global", "rule": {"pacing": "measured"}, "evidence": "用户明确选择", "status": "approved", "approval_id": "ok-1"}
        ]
    }

    with pytest.raises(PermissionError):
        preferences.apply_approved_preferences(proposal=proposal, target_path=target, approval_id="wrong")
    assert not target.exists()


def test_approved_preferences_are_scoped_and_previous_version_is_snapshotted(tmp_path: Path) -> None:
    preferences = _load_preferences()
    target = tmp_path / "personal_preferences.json"
    target.write_text(json.dumps({"version": 1, "global": {"pacing": "restrained"}, "types": {}, "projects": {}}), encoding="utf-8")
    proposal = {
        "proposals": [
            {"rule_id": "r1", "scope": "global", "rule": {"caption_style": "card"}, "evidence": "多项目确认", "status": "approved", "approval_id": "approve-7"},
            {"rule_id": "r2", "scope": "type", "target_key": "brand_story", "rule": {"insert_density": "balanced"}, "evidence": "品牌故事确认", "status": "approved", "approval_id": "approve-7"},
            {"rule_id": "r3", "scope": "project_only", "target_key": "demo", "rule": {"transition_seconds": 0.6}, "evidence": "本项目确认", "status": "approved", "approval_id": "approve-7"},
        ]
    }

    updated = preferences.apply_approved_preferences(proposal=proposal, target_path=target, approval_id="approve-7")

    assert updated["global"]["pacing"] == "restrained"
    assert updated["global"]["caption_style"] == "card"
    assert updated["types"]["brand_story"]["insert_density"] == "balanced"
    assert updated["projects"]["demo"]["transition_seconds"] == 0.6
    snapshots = list((tmp_path / "history").glob("个人偏好-*.json"))
    assert len(snapshots) == 1
    assert json.loads(snapshots[0].read_text(encoding="utf-8"))["version"] == 1
