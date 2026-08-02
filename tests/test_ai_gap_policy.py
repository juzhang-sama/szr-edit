import importlib.util
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def _load_validator():
    path = ROOT / "scripts" / "验证工件.py"
    spec = importlib.util.spec_from_file_location("editorial_ai_policy", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _proposal(classification: str = "visual_gap") -> dict:
    return {
        "gap_id": "gap-1",
        "classification": classification,
        "status": "proposal_only_not_called",
        "purpose": "解释抽象概念",
        "truth_boundary": "只表达抽象处境，不代表真实人物、门店或历史",
        "provider": "fake-provider",
        "model": "fake-model",
        "estimated_cost_usd": 0.1,
        "duration_seconds": 3,
        "local_alternative": "主讲人全屏",
    }


def test_direct_match_cannot_become_ai_gap_proposal() -> None:
    validator = _load_validator()
    data = {"proposals": [{**_proposal(), "classification": "direct_match"}]}
    errors = validator.validate_artifact("AI缺口提案", data)
    assert any("classification" in error for error in errors)


def test_weak_match_requires_separate_gap_approval() -> None:
    validator = _load_validator()
    data = {"proposals": [_proposal("weak_match")]}
    errors = validator.validate_artifact("AI缺口提案", data)
    assert any("weak_match_approval_id" in error for error in errors)


def test_call_requires_matching_explicit_approval() -> None:
    validator = _load_validator()
    proposal = {**_proposal(), "status": "approved", "approval_id": "approval-ai-001"}

    assert validator.authorize_ai_call(proposal, "approval-ai-001")["authorized"] is True
    with pytest.raises(PermissionError, match="approval"):
        validator.authorize_ai_call(proposal, "different-approval")


def test_failed_ai_may_only_fallback_to_anchor_or_approved_local_asset() -> None:
    validator = _load_validator()

    assert validator.validate_ai_fallback({"type": "anchor_fullscreen"}) == []
    assert validator.validate_ai_fallback({"type": "local_asset", "asset_id": "approved-1", "approved": True}) == []
    assert validator.validate_ai_fallback({"type": "provider_swap", "provider": "other"})


def test_fake_provider_policy_never_executes_network_call() -> None:
    validator = _load_validator()
    proposal = {**_proposal(), "status": "approved", "approval_id": "approval-ai-002"}
    authorization = validator.authorize_ai_call(proposal, "approval-ai-002")
    assert authorization == {
        "authorized": True,
        "gap_id": "gap-1",
        "provider": "fake-provider",
        "model": "fake-model",
        "estimated_cost_usd": 0.1,
    }

