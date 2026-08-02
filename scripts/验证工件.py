from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_FILES = {
    "工作流契约": "工作流契约.schema.json",
    "素材盘点": "素材盘点.schema.json",
    "语义匹配": "语义匹配.schema.json",
    "AI缺口提案": "AI缺口提案.schema.json",
    "节奏方案": "节奏方案.schema.json",
    "Remotion参数": "Remotion参数.schema.json",
    "渲染验收": "渲染验收.schema.json",
    "偏好提案": "偏好提案.schema.json",
}
PROTECTED_DEFAULTS = {
    "anchor_policy": "protect_complete",
    "ai_policy": "explicit_approval",
    "local_assets_first": True,
}


def _deep_merge(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(base)
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def merge_contract(preset: dict, preferences: dict, project: dict) -> dict:
    """Merge defaults without allowing preferences to weaken safety constraints."""
    safe_preferences = copy.deepcopy(preferences)
    for key, protected_value in PROTECTED_DEFAULTS.items():
        if preset.get(key) == protected_value and safe_preferences.get(key) != protected_value:
            safe_preferences.pop(key, None)
    merged = _deep_merge(preset, safe_preferences)
    return _deep_merge(merged, project)


def _schema_errors(kind: str, data: dict) -> list[str]:
    filename = SCHEMA_FILES.get(kind)
    if filename is None:
        return [f"unknown artifact kind: {kind}"]
    schema = json.loads((ROOT / "schemas" / filename).read_text(encoding="utf-8"))
    errors = Draft202012Validator(schema).iter_errors(data)
    return [f"{'.'.join(str(part) for part in error.absolute_path) or '$'}: {error.message}" for error in sorted(errors, key=lambda item: list(item.absolute_path))]


def validate_artifact(kind: str, data: dict) -> list[str]:
    """Return every schema and cross-field error for an editorial artifact."""
    errors = _schema_errors(kind, data)
    if kind == "AI缺口提案":
        for index, proposal in enumerate(data.get("proposals", [])):
            if proposal.get("classification") == "weak_match" and not proposal.get("weak_match_approval_id"):
                errors.append(f"proposals.{index}.weak_match_approval_id: required before treating weak_match as an AI gap")
            if proposal.get("status") in {"approved", "called", "completed", "failed"} and not proposal.get("approval_id"):
                errors.append(f"proposals.{index}.approval_id: required after approval")
    elif kind == "节奏方案":
        decisions = data.get("decisions", [])
        for index, decision in enumerate(decisions):
            window = decision.get("source_window", [])
            duration = decision.get("asset_duration_seconds")
            if len(window) == 2 and isinstance(duration, (int, float)):
                if window[0] >= window[1] or window[1] > duration:
                    errors.append(f"decisions.{index}.source_window: outside asset duration")
            timeline = decision.get("timeline_window", [])
            render = decision.get("render_window", [])
            dwell = decision.get("effective_dwell_seconds")
            transition = decision.get("transition_seconds", 0)
            if len(timeline) == 2 and isinstance(dwell, (int, float)):
                visible = timeline[1] - timeline[0]
                if dwell > visible + 1e-6:
                    errors.append(f"decisions.{index}.effective_dwell_seconds: transition handles do not count as dwell")
            if len(timeline) == 2 and len(render) == 2 and isinstance(transition, (int, float)):
                if render[0] > timeline[0] - transition + 1e-6 or render[1] < timeline[1] + transition - 1e-6:
                    errors.append(f"decisions.{index}.render_window: missing transition handles")
        for index, (previous, current) in enumerate(zip(decisions, decisions[1:]), start=1):
            previous_window = previous.get("timeline_window", [])
            current_window = current.get("timeline_window", [])
            if len(previous_window) != 2 or len(current_window) != 2:
                continue
            gap = current_window[0] - previous_window[1]
            if (
                0 <= gap < 0.5
                and previous.get("visual_chapter") == current.get("visual_chapter")
                and previous.get("main_state") != current.get("main_state")
            ):
                errors.append(f"decisions.{index}.main_state: short gap must keep the same main state")
    elif kind == "素材盘点":
        for index, asset in enumerate(data.get("assets", [])):
            if asset.get("brand_evidence") and asset.get("allow_occlusion"):
                errors.append(f"assets.{index}.allow_occlusion: brand evidence must remain visible")
    return errors


def rhythm_warnings(data: dict) -> list[str]:
    """Return density hints; warnings never invalidate a semantic edit."""
    duration = data.get("duration_seconds", 0)
    budget = data.get("visual_change_budget_per_minute")
    if not isinstance(duration, (int, float)) or duration <= 0 or not isinstance(budget, list) or len(budget) != 2:
        return []
    rate = len(data.get("decisions", [])) * 60 / duration
    if rate < budget[0]:
        return [f"under budget: {rate:.1f} visual changes/min; keep if semantics justify it"]
    if rate > budget[1]:
        return [f"over budget: {rate:.1f} visual changes/min; remove weak or repetitive inserts"]
    return []


def authorize_ai_call(proposal: dict, approval_id: str) -> dict:
    """Validate approval evidence and return call metadata without invoking a provider."""
    if proposal.get("status") != "approved":
        raise PermissionError("AI proposal is not in approved state")
    if not approval_id or proposal.get("approval_id") != approval_id:
        raise PermissionError("AI approval does not match the proposal")
    if proposal.get("classification") == "weak_match" and not proposal.get("weak_match_approval_id"):
        raise PermissionError("weak_match needs separate gap approval")
    return {
        "authorized": True,
        "gap_id": proposal["gap_id"],
        "provider": proposal["provider"],
        "model": proposal["model"],
        "estimated_cost_usd": proposal["estimated_cost_usd"],
    }


def validate_ai_fallback(fallback: dict) -> list[str]:
    """Allow only truthful, already-authorized fallbacks after generation failure."""
    if fallback.get("type") == "anchor_fullscreen":
        return []
    if fallback.get("type") == "local_asset" and fallback.get("approved") and fallback.get("asset_id"):
        return []
    return ["AI fallback must be anchor_fullscreen or an approved local_asset; provider/runtime swaps need new approval"]
