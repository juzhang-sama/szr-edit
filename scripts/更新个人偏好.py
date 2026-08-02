from __future__ import annotations

import argparse
import copy
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def _load_validator():
    path = ROOT / "scripts" / "验证工件.py"
    spec = importlib.util.spec_from_file_location("editorial_preference_validator", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载工件校验器：{path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _changes(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    return {key: copy.deepcopy(value) for key, value in after.items() if before.get(key) != value}


def _rhythm_summary(plan: dict[str, Any]) -> dict[str, Any]:
    decisions = plan.get("decisions", [])
    duration = float(plan.get("duration_seconds", 0) or 0)
    if not decisions:
        return {"visual_changes_per_minute": 0.0, "average_transition_seconds": 0.0, "average_dwell_seconds": 0.0}
    return {
        "visual_changes_per_minute": round(len(decisions) * 60 / duration, 3) if duration else 0.0,
        "average_transition_seconds": round(sum(item.get("transition_seconds", 0) for item in decisions) / len(decisions), 3),
        "average_dwell_seconds": round(sum(item.get("effective_dwell_seconds", 0) for item in decisions) / len(decisions), 3),
    }


def propose_preferences(
    *,
    initial_preset: dict[str, Any],
    final_contract: dict[str, Any],
    initial_rhythm: dict[str, Any],
    final_rhythm: dict[str, Any],
    initial_visual: dict[str, Any],
    final_visual: dict[str, Any],
    project_id: str,
    project_type: str,
) -> dict[str, Any]:
    """Compare approved artifacts; never infer global preference from one project."""
    candidates: list[tuple[str, dict[str, Any], str]] = []
    contract_changes = _changes(initial_preset, final_contract)
    if contract_changes:
        candidates.append(("contract", {"contract": contract_changes}, "初始预设与最终项目契约存在已确认差异"))
    initial_rhythm_summary = _rhythm_summary(initial_rhythm)
    final_rhythm_summary = _rhythm_summary(final_rhythm)
    rhythm_changes = _changes(initial_rhythm_summary, final_rhythm_summary)
    if rhythm_changes:
        candidates.append(("rhythm", {"rhythm": rhythm_changes}, "初版与终版节奏统计存在已确认差异"))
    visual_changes = _changes(initial_visual, final_visual)
    if visual_changes:
        candidates.append(("visual", {"visual": visual_changes}, "初版与终版视觉参数存在已确认差异"))

    proposals = [
        {
            "rule_id": f"{project_id}-{name}-{index:03d}",
            "scope": "project_only",
            "target_key": project_id,
            "project_type": project_type,
            "rule": rule,
            "evidence": evidence,
            "status": "proposed",
        }
        for index, (name, rule, evidence) in enumerate(candidates, start=1)
    ]
    result = {"version": 1, "project_id": project_id, "project_type": project_type, "proposals": proposals}
    errors = _load_validator().validate_artifact("偏好提案", result)
    if errors:
        raise ValueError("偏好提案无效：" + "; ".join(errors))
    return result


def write_proposal(path: Path | str, proposal: dict[str, Any], *, force: bool = False) -> Path:
    target = Path(path)
    if target.exists() and not force:
        raise FileExistsError(f"偏好提案已存在：{target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(proposal, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def _deep_merge(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(base)
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def apply_approved_preferences(
    *, proposal: dict[str, Any], target_path: Path | str, approval_id: str
) -> dict[str, Any]:
    errors = _load_validator().validate_artifact("偏好提案", proposal)
    if errors:
        raise ValueError("偏好提案无效：" + "; ".join(errors))
    pending = [item for item in proposal["proposals"] if item.get("status") == "proposed"]
    if pending:
        raise PermissionError("偏好提案仍有未批准项，禁止写入个人偏好")
    approved = [item for item in proposal["proposals"] if item.get("status") == "approved"]
    if not approved or any(item.get("approval_id") != approval_id for item in approved):
        raise PermissionError("approval_id 与已批准偏好不匹配")

    target = Path(target_path)
    current = (
        json.loads(target.read_text(encoding="utf-8"))
        if target.exists()
        else {"version": 0, "global": {}, "types": {}, "projects": {}}
    )
    updated = copy.deepcopy(current)
    updated.setdefault("global", {})
    updated.setdefault("types", {})
    updated.setdefault("projects", {})
    for item in approved:
        scope = item["scope"]
        rule = item["rule"]
        if scope == "global":
            updated["global"] = _deep_merge(updated["global"], rule)
        elif scope == "type":
            key = item.get("target_key")
            if not key:
                raise ValueError("type 偏好缺少 target_key")
            updated["types"][key] = _deep_merge(updated["types"].get(key, {}), rule)
        elif scope == "project_only":
            key = item.get("target_key")
            if not key:
                raise ValueError("project_only 偏好缺少 target_key")
            updated["projects"][key] = _deep_merge(updated["projects"].get(key, {}), rule)
    updated["version"] = int(current.get("version", 0)) + 1
    updated["last_approval_id"] = approval_id

    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        snapshot = target.parent / "history" / f"个人偏好-{timestamp}.json"
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    target.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return updated


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="提出或应用经明确批准的口播剪辑个人偏好。")
    subparsers = parser.add_subparsers(dest="action", required=True)
    apply_parser = subparsers.add_parser("apply")
    apply_parser.add_argument("--proposal", type=Path, required=True)
    apply_parser.add_argument("--target", type=Path, required=True)
    apply_parser.add_argument("--approval-id", required=True)
    args = parser.parse_args()
    if args.action == "apply":
        apply_approved_preferences(proposal=_read_json(args.proposal), target_path=args.target, approval_id=args.approval_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
