import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image


SKILL_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SKILL_ROOT.parents[1]
FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "minimal-project"


def _load_script(filename: str, module_name: str):
    path = SKILL_ROOT / "scripts" / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _make_media(tmp_path: Path) -> tuple[Path, Path]:
    anchor = tmp_path / "anchor.mp4"
    insert = tmp_path / "insert.png"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=0xD8C9B8:s=180x320:r=30:d=2",
         "-f", "lavfi", "-i", "sine=frequency=500:sample_rate=48000:duration=2", "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(anchor)],
        check=True,
    )
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=0x5B7C99:s=20x10", "-frames:v", "1", "-update", "1", str(insert)],
        check=True,
    )
    return anchor, insert


def test_minimal_project_reaches_qa_gate_without_ai_calls(tmp_path: Path) -> None:
    doctor = _load_script("环境诊断.py", "e2e_doctor")
    project_adapter = _load_script("创建OpenMontage项目.py", "e2e_project")
    props_builder = _load_script("构建Remotion参数.py", "e2e_props")
    renderer = _load_script("渲染预览.py", "e2e_render")
    qa = _load_script("验收成片.py", "e2e_qa")
    contract = json.loads((FIXTURE_ROOT / "contract.json").read_text(encoding="utf-8"))
    environment = doctor.diagnose(openmontage_path=REPO_ROOT, target_path=tmp_path, provider_summary={})
    assert environment["checks"]["openmontage"]["status"] == "passed"

    projects = tmp_path / "projects"
    project = project_adapter.create_project(
        openmontage_root=REPO_ROOT,
        projects_dir=projects,
        project_id="minimal-editorial",
        title="最小口播增强演练",
        contract=contract,
        duration_seconds=2,
    )
    assert json.loads((project / "checkpoint_idea.json").read_text(encoding="utf-8"))["status"] == "awaiting_human"
    project_adapter.approve_workflow(
        openmontage_root=REPO_ROOT,
        projects_dir=projects,
        project_id="minimal-editorial",
        approval_id="fixture-approval",
    )

    anchor, insert = _make_media(tmp_path)
    public = tmp_path / "public"
    rhythm = {
        "duration_seconds": 2,
        "hook_plan": {"window": [0, 2], "strategy": "insert_first", "visual_change_required": True,
                      "first_visual_change_seconds": 0, "reason": "测试素材立即出现"},
        "decisions": [{
            "asset_id": "insert-1", "asset_duration_seconds": 2, "speech_window": [0, 2], "source_window": [0, 1],
            "timeline_window": [0, 2], "render_window": [0, 2], "effective_dwell_seconds": 2,
            "transition_seconds": 0, "transition_type": "crossfade", "pip_enter_seconds": 0.2,
            "pip_exit_seconds": 0.2, "visual_chapter": "fixture", "role": "visual_only",
            "layout": "landscape", "main_state": "pip_left", "reason": "端到端本地素材演练",
            "display_copy": "", "rejected_alternatives": []
        }],
    }
    catalog = {"assets": [{
        "asset_id": "insert-1", "path": str(insert), "media_type": "image", "width": 20, "height": 10,
        "brand_evidence": False, "allow_occlusion": True
    }]}
    props = props_builder.build_props(
        contract=contract, asset_catalog=catalog, rhythm_plan=rhythm, captions=[], anchor_path=anchor,
        public_dir=public, input_versions={"ai_calls": 0},
    )
    props_path = tmp_path / "props.json"
    props_path.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")

    browser = REPO_ROOT / "remotion-composer" / "node_modules" / ".remotion" / "chrome-headless-shell" / "win64" / "chrome-headless-shell-win64" / "chrome-headless-shell.exe"
    visual = tmp_path / "visual.mp4"
    renderer.render_preview(
        template_dir=SKILL_ROOT / "remotion-template", props_path=props_path, output_path=visual,
        full_render=True, browser_executable=browser, public_dir=public,
    )
    still = tmp_path / "no-upscale-proof.png"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", "1", "-i", str(visual), "-frames:v", "1", str(still)],
        check=True,
    )
    image = Image.open(still).convert("RGB")
    matching = [
        (x, y)
        for y in range(image.height)
        for x in range(image.width)
        if sum(abs(channel - target) for channel, target in zip(image.getpixel((x, y)), (91, 124, 153))) < 36
    ]
    assert matching
    rendered_width = max(x for x, _ in matching) - min(x for x, _ in matching) + 1
    rendered_height = max(y for _, y in matching) - min(y for _, y in matching) + 1
    assert rendered_width <= 22
    assert rendered_height <= 12
    final = tmp_path / "project-final.mp4"
    delivery = tmp_path / "delivery-final.mp4"
    qa.mux_original_audio(visual_path=visual, anchor_path=anchor, output_path=final)
    shutil.copy2(final, delivery)
    report = qa.run_qa(
        final_path=final, anchor_path=anchor, delivery_path=delivery, expected_width=720, expected_height=1280,
        expected_fps=30, expected_duration_seconds=2, duration_tolerance_seconds=0.2,
    )
    checkpoint = qa.write_compose_checkpoint(
        openmontage_root=REPO_ROOT, projects_dir=projects, project_id="minimal-editorial", report=report,
    )

    assert report["status"] == "awaiting_human"
    assert props["inputVersions"]["ai_calls"] == 0
    assert json.loads(checkpoint.read_text(encoding="utf-8"))["status"] == "awaiting_human"
