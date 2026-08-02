import importlib.util
import json
from pathlib import Path

import pytest


SKILL_ROOT = Path(__file__).resolve().parents[1]
OPENMONTAGE_ROOT = SKILL_ROOT.parents[1]


def _load_adapter():
    path = SKILL_ROOT / "scripts" / "创建OpenMontage项目.py"
    spec = importlib.util.spec_from_file_location("editorial_openmontage_adapter", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _contract() -> dict:
    return {
        "preset": "brand_story",
        "execution_mode": "precision",
        "anchor_policy": "protect_complete",
        "local_assets_first": True,
        "ai_policy": "explicit_approval",
        "insert_density": "restrained",
        "pacing": "measured",
        "require_timeline_approval": True,
        "require_smoke_preview": True,
        "caption_style": {
            "font_family": "SimHei", "font_size": 28, "max_chars_per_line": 14, "max_lines": 2,
            "bottom_margin": 92, "background_color": "rgba(24,22,19,0.82)", "text_color": "#ffffff",
            "highlight_color": "#f4c95d",
        },
        "target": {"platform": "douyin", "width": 720, "height": 1280, "fps": 30},
    }


def test_initializes_real_hybrid_project_with_workflow_gate(tmp_path: Path) -> None:
    adapter = _load_adapter()
    project_dir = adapter.create_project(
        openmontage_root=OPENMONTAGE_ROOT,
        projects_dir=tmp_path,
        project_id="editorial-demo",
        title="品牌故事",
        contract=_contract(),
        duration_seconds=60,
    )

    marker = json.loads((project_dir / "project.json").read_text(encoding="utf-8"))
    checkpoint = json.loads((project_dir / "checkpoint_idea.json").read_text(encoding="utf-8"))
    decision_log = json.loads((project_dir / "decision_log.json").read_text(encoding="utf-8"))

    assert marker["pipeline_type"] == "hybrid"
    assert marker["workflow_profile"] == "source-led editorial talking-head"
    assert (project_dir / "workflow_contract.json").exists()
    assert checkpoint["status"] == "awaiting_human"
    assert checkpoint["human_approval_required"] is True
    assert decision_log["decisions"][0]["selected"] == "hybrid"


def test_unapproved_workflow_blocks_analysis_and_render(tmp_path: Path) -> None:
    adapter = _load_adapter()
    project_dir = adapter.create_project(
        openmontage_root=OPENMONTAGE_ROOT,
        projects_dir=tmp_path,
        project_id="editorial-blocked",
        title="口播视频",
        contract=_contract(),
        duration_seconds=30,
    )

    with pytest.raises(PermissionError, match="workflow contract"):
        adapter.ensure_action_allowed(project_dir, "batch_analysis")
    with pytest.raises(PermissionError, match="workflow contract"):
        adapter.ensure_action_allowed(project_dir, "render")


def test_approval_completes_gate_and_preserves_history(tmp_path: Path) -> None:
    adapter = _load_adapter()
    project_dir = adapter.create_project(
        openmontage_root=OPENMONTAGE_ROOT,
        projects_dir=tmp_path,
        project_id="editorial-approved",
        title="口播视频",
        contract=_contract(),
        duration_seconds=30,
    )

    adapter.approve_workflow(
        openmontage_root=OPENMONTAGE_ROOT,
        projects_dir=tmp_path,
        project_id="editorial-approved",
        approval_id="approval-001",
    )

    checkpoint = json.loads((project_dir / "checkpoint_idea.json").read_text(encoding="utf-8"))
    contract = json.loads((project_dir / "workflow_contract.json").read_text(encoding="utf-8"))
    assert checkpoint["status"] == "completed"
    assert checkpoint["human_approved"] is True
    assert contract["approval"]["approval_id"] == "approval-001"
    assert list((project_dir / "history").glob("checkpoint_idea_*.json"))
    adapter.ensure_action_allowed(project_dir, "batch_analysis")


def test_runtime_revision_is_appended_with_same_subject(tmp_path: Path) -> None:
    adapter = _load_adapter()
    project_dir = adapter.create_project(
        openmontage_root=OPENMONTAGE_ROOT,
        projects_dir=tmp_path,
        project_id="editorial-runtime",
        title="口播视频",
        contract=_contract(),
        duration_seconds=30,
    )
    subject = "Composition runtime for editorial delivery"

    adapter.record_decision(
        project_dir,
        decision_id="runtime-001",
        stage="idea",
        category="render_runtime_selection",
        subject=subject,
        options_considered=[
            {"option_id": "remotion", "label": "Remotion", "score": 0.9, "reason": "适合连续 PiP 动画"},
            {"option_id": "hyperframes", "label": "HyperFrames", "score": 0.6, "reason": "更适合 GSAP 字效"},
            {"option_id": "ffmpeg", "label": "FFmpeg", "score": 0.4, "reason": "动画能力有限"},
        ],
        selected="remotion",
        reason="用户选择可复用 React 合成",
        user_approved=True,
    )
    adapter.record_decision(
        project_dir,
        decision_id="runtime-002",
        stage="idea",
        category="render_runtime_selection",
        subject=subject,
        options_considered=[
            {"option_id": "remotion", "label": "Remotion", "score": 0.4, "reason": "当前环境失效", "rejected_because": "runtime unavailable"},
            {"option_id": "ffmpeg", "label": "FFmpeg", "score": 0.8, "reason": "用户批准降级"},
        ],
        selected="ffmpeg",
        reason="用户明确批准 runtime 变更",
        user_approved=True,
    )

    decisions = json.loads((project_dir / "decision_log.json").read_text(encoding="utf-8"))["decisions"]
    revisions = [item for item in decisions if item["category"] == "render_runtime_selection"]
    assert [item["subject"] for item in revisions] == [subject, subject]
    assert [item["selected"] for item in revisions] == ["remotion", "ffmpeg"]
