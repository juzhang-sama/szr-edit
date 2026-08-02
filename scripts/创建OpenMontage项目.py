from __future__ import annotations

import argparse
import json
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import jsonschema


SKILL_ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def _openmontage_imports(root: Path) -> Iterator[None]:
    value = str(root.resolve())
    sys.path.insert(0, value)
    try:
        yield
    finally:
        if sys.path and sys.path[0] == value:
            sys.path.pop(0)


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _validate_contract(contract: dict) -> None:
    schema = _read_json(SKILL_ROOT / "schemas" / "工作流契约.schema.json")
    jsonschema.validate(contract, schema)


def _brief(title: str, contract: dict, duration_seconds: float) -> dict:
    platform = contract.get("target", {}).get("platform", "generic")
    platform_map = {"douyin": "tiktok", "抖音": "tiktok"}
    return {
        "version": "1.0",
        "title": title,
        "hook": "以完整口播为叙事锚点，由本地素材补充解释。",
        "key_points": ["保护主素材", "本地素材优先", "按语义安排贴片与节奏"],
        "tone": contract.get("pacing", "measured"),
        "style": contract.get("preset", "general_talking_head"),
        "target_platform": platform_map.get(platform, platform if platform in {"youtube", "instagram", "tiktok", "linkedin", "generic"} else "generic"),
        "target_duration_seconds": duration_seconds,
        "metadata": {
            "workflow_profile": "source-led editorial talking-head",
            "workflow_contract_ref": "workflow_contract.json",
            "anchor_policy": contract["anchor_policy"],
        },
    }


def _pipeline_decision(project_id: str) -> dict:
    return {
        "version": "1.0",
        "project_id": project_id,
        "decisions": [
            {
                "decision_id": "workflow-pipeline-001",
                "stage": "idea",
                "category": "pipeline_selection",
                "subject": "Pipeline for source-led editorial talking-head video",
                "options_considered": [
                    {"option_id": "hybrid", "label": "Hybrid", "score": 1.0, "reason": "主素材与支持视觉共同构成成片"},
                    {"option_id": "talking-head", "label": "Talking Head", "score": 0.6, "reason": "支持素材治理不足", "rejected_because": "需要完整 hybrid 确认门"},
                ],
                "selected": "hybrid",
                "reason": "复用 OpenMontage hybrid pipeline，不建立平行状态机。",
                "user_visible": True,
                "user_approved": False,
                "confidence": 1.0,
            }
        ],
    }


def create_project(
    *,
    openmontage_root: str | Path,
    projects_dir: str | Path,
    project_id: str,
    title: str,
    contract: dict,
    duration_seconds: float,
    open_board: bool = False,
) -> Path:
    root = Path(openmontage_root).resolve()
    projects = Path(projects_dir).resolve()
    _validate_contract(contract)
    with _openmontage_imports(root):
        from lib.checkpoint import init_project, write_checkpoint

        project_dir = init_project(project_id, title=title, pipeline_type="hybrid", pipeline_dir=projects)
        marker_path = project_dir / "project.json"
        marker = _read_json(marker_path)
        marker["workflow_profile"] = "source-led editorial talking-head"
        _write_json(marker_path, marker)

        contract_data = dict(contract)
        contract_data["approval"] = {"status": "awaiting_human", "approval_id": None}
        _write_json(project_dir / "workflow_contract.json", contract_data)
        write_checkpoint(
            projects,
            project_id,
            "idea",
            "awaiting_human",
            {"brief": _brief(title, contract, duration_seconds), "decision_log": _pipeline_decision(project_id)},
            pipeline_type="hybrid",
            human_approval_required=True,
            metadata={"gate": "workflow_contract", "workflow_profile": "source-led editorial talking-head"},
        )

    if open_board:
        subprocess.run([sys.executable, "-m", "backlot", "open", project_id], cwd=root, check=False)
    return project_dir


def approve_workflow(
    *, openmontage_root: str | Path, projects_dir: str | Path, project_id: str, approval_id: str
) -> Path:
    root = Path(openmontage_root).resolve()
    projects = Path(projects_dir).resolve()
    project_dir = projects / project_id
    checkpoint = _read_json(project_dir / "checkpoint_idea.json")
    contract = _read_json(project_dir / "workflow_contract.json")
    contract["approval"] = {"status": "approved", "approval_id": approval_id}
    _write_json(project_dir / "workflow_contract.json", contract)
    with _openmontage_imports(root):
        from lib.checkpoint import write_checkpoint

        return write_checkpoint(
            projects,
            project_id,
            "idea",
            "completed",
            checkpoint["artifacts"],
            pipeline_type="hybrid",
            human_approval_required=True,
            human_approved=True,
            metadata={"gate": "workflow_contract", "approval_id": approval_id},
        )


def ensure_action_allowed(project_dir: str | Path, action: str) -> None:
    project = Path(project_dir)
    contract = _read_json(project / "workflow_contract.json")
    checkpoint = _read_json(project / "checkpoint_idea.json")
    approved = contract.get("approval", {}).get("status") == "approved" and checkpoint.get("status") == "completed"
    if action in {"batch_analysis", "ai_call", "render"} and not approved:
        raise PermissionError(f"workflow contract is awaiting human approval; action blocked: {action}")


def record_decision(
    project_dir: str | Path,
    *,
    decision_id: str,
    stage: str,
    category: str,
    subject: str,
    options_considered: list[dict[str, Any]],
    selected: str,
    reason: str,
    user_approved: bool,
) -> None:
    path = Path(project_dir) / "decision_log.json"
    log = _read_json(path)
    if any(item.get("decision_id") == decision_id for item in log.get("decisions", [])):
        raise ValueError(f"decision_id already exists: {decision_id}")
    entry = {
        "decision_id": decision_id,
        "stage": stage,
        "category": category,
        "subject": subject,
        "options_considered": options_considered,
        "selected": selected,
        "reason": reason,
        "user_visible": True,
        "user_approved": user_approved,
    }
    schema_path = SKILL_ROOT.parents[1] / "schemas" / "artifacts" / "decision_log.schema.json"
    candidate = {**log, "decisions": [*log.get("decisions", []), entry]}
    jsonschema.validate(candidate, _read_json(schema_path))
    _write_json(path, candidate)


def main() -> int:
    parser = argparse.ArgumentParser(description="创建 source-led editorial OpenMontage 项目")
    parser.add_argument("--openmontage", type=Path, required=True)
    parser.add_argument("--projects-dir", type=Path, required=True)
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--duration", type=float, required=True)
    parser.add_argument("--open-board", action="store_true")
    args = parser.parse_args()
    project = create_project(
        openmontage_root=args.openmontage,
        projects_dir=args.projects_dir,
        project_id=args.project_id,
        title=args.title,
        contract=_read_json(args.contract),
        duration_seconds=args.duration,
        open_board=args.open_board,
    )
    print(project)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

