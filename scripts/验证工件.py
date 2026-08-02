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
ROLE_MINIMUM_DWELL_SECONDS = {
    "visual_only": 1.8,
    "short_title": 2.3,
    "full_explanation": 3.0,
    "brand_evidence": 2.5,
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
        duration = data.get("duration_seconds")
        hook = data.get("hook_plan", {})
        hook_window = hook.get("window", [])
        if len(hook_window) == 2 and isinstance(duration, (int, float)):
            if abs(hook_window[0]) > 1e-6 or hook_window[1] > min(3, duration) + 1e-6:
                errors.append("hook_plan.window: must start at 0 and finish within the first three seconds")
            first_change = hook.get("first_visual_change_seconds")
            if isinstance(first_change, (int, float)) and not hook_window[0] <= first_change <= hook_window[1]:
                errors.append("hook_plan.first_visual_change_seconds: must fall inside hook window")
        if hook.get("strategy") == "title_first" and not str(hook.get("title", "")).strip():
            errors.append("hook_plan.title: title_first requires a non-empty title")
        decisions = data.get("decisions", [])
        if len(hook_window) == 2 and decisions:
            first_render_starts = [item.get("render_window", [None])[0] for item in decisions if len(item.get("render_window", [])) == 2]
            first_render_starts = [item for item in first_render_starts if isinstance(item, (int, float))]
            if first_render_starts:
                earliest_change = min(first_render_starts)
                declared_change = hook.get("first_visual_change_seconds")
                if hook.get("visual_change_required") and isinstance(declared_change, (int, float)):
                    if abs(earliest_change - declared_change) > 0.25:
                        errors.append("hook_plan.first_visual_change_seconds: must match the first rendered visual change")
                elif not hook.get("visual_change_required") and earliest_change < hook_window[1] - 1e-6:
                    errors.append("hook_plan.visual_change_required: false conflicts with a visual change inside the hook window")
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
            speech = decision.get("speech_window", [])
            for field_name, field_window in (("speech_window", speech), ("timeline_window", timeline), ("render_window", render)):
                if len(field_window) == 2 and isinstance(duration, (int, float)):
                    if field_window[0] >= field_window[1] or field_window[1] > data["duration_seconds"] + 1e-6:
                        errors.append(f"decisions.{index}.{field_name}: outside project duration or not increasing")
            role = decision.get("role")
            minimum_dwell = ROLE_MINIMUM_DWELL_SECONDS.get(role)
            if isinstance(dwell, (int, float)) and minimum_dwell is not None and dwell + 1e-6 < minimum_dwell:
                errors.append(
                    f"decisions.{index}.effective_dwell_seconds: minimum dwell for {role} is {minimum_dwell:.1f}s"
                )
            if len(timeline) == 2 and isinstance(dwell, (int, float)):
                visible = timeline[1] - timeline[0]
                if dwell > visible + 1e-6:
                    errors.append(f"decisions.{index}.effective_dwell_seconds: transition handles do not count as dwell")
            if len(timeline) == 2 and len(render) == 2 and isinstance(transition, (int, float)):
                if render[0] > timeline[0] - transition + 1e-6 or render[1] < timeline[1] + transition - 1e-6:
                    errors.append(f"decisions.{index}.render_window: missing transition handles")
            if len(speech) == 2 and len(timeline) == 2:
                if timeline[0] < speech[0] - 1e-6 or timeline[1] > speech[1] + 1e-6:
                    errors.append(f"decisions.{index}.timeline_window: must stay inside speech_window")
            display_copy = str(decision.get("display_copy", "")).strip()
            title = str(decision.get("title", "")).strip()
            if role == "visual_only" and (display_copy or title):
                errors.append(f"decisions.{index}: visual_only must not contain title or display_copy")
            elif role == "short_title" and (not title or display_copy):
                errors.append(f"decisions.{index}: short_title requires title and an empty display_copy")
            elif role == "full_explanation" and not display_copy:
                errors.append(f"decisions.{index}: full_explanation requires display_copy")
            if decision.get("role") == "brand_evidence":
                if decision.get("layout") != "brand_evidence" or decision.get("main_state") != "hidden":
                    errors.append(f"decisions.{index}: 品牌证据 must use brand_evidence layout with hidden anchor")
                if decision.get("display_copy"):
                    errors.append(f"decisions.{index}.display_copy: 品牌证据 must not be covered by explanation copy")
        for index, (previous, current) in enumerate(zip(decisions, decisions[1:]), start=1):
            previous_window = previous.get("timeline_window", [])
            current_window = current.get("timeline_window", [])
            if len(previous_window) != 2 or len(current_window) != 2:
                continue
            previous_render = previous.get("render_window", [])
            current_render = current.get("render_window", [])
            if len(previous_render) == 2 and len(current_render) == 2 and current_render[0] < previous_render[0]:
                errors.append(f"decisions.{index}.render_window: decisions must be ordered by render start")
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
