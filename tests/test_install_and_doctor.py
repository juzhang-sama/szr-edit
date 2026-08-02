import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _load_script(filename: str, module_name: str):
    path = ROOT / "scripts" / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_dry_run_does_not_copy_files(tmp_path: Path) -> None:
    installer = _load_script("安装Skill.py", "editorial_installer")
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    (source / "SKILL.md").write_text("skill", encoding="utf-8")

    report = installer.install_skill(source, target, dry_run=True)

    assert report["status"] == "dry_run"
    assert report["files"] == ["SKILL.md"]
    assert not target.exists()


def test_install_excludes_secrets_media_and_large_dependencies(tmp_path: Path) -> None:
    installer = _load_script("安装Skill.py", "editorial_installer_excludes")
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    (source / "SKILL.md").write_text("skill", encoding="utf-8")
    (source / ".env").write_text("TOKEN=secret", encoding="utf-8")
    (source / "clip.mp4").write_bytes(b"media")
    (source / "node_modules").mkdir()
    (source / "node_modules" / "package.js").write_text("large", encoding="utf-8")
    (source / "dist-tests").mkdir()
    (source / "dist-tests" / "compiled.js").write_text("generated", encoding="utf-8")
    (source / ".remotion").mkdir()
    (source / ".remotion" / "browser.exe").write_bytes(b"browser")

    report = installer.install_skill(source, target)

    assert report["status"] == "installed"
    assert (target / "SKILL.md").exists()
    assert not (target / ".env").exists()
    assert not (target / "clip.mp4").exists()
    assert not (target / "node_modules").exists()
    assert not (target / "dist-tests").exists()
    assert not (target / ".remotion").exists()


def test_force_install_creates_timestamped_backup(tmp_path: Path) -> None:
    installer = _load_script("安装Skill.py", "editorial_installer_backup")
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()
    (source / "SKILL.md").write_text("new", encoding="utf-8")
    (target / "SKILL.md").write_text("old", encoding="utf-8")

    report = installer.install_skill(source, target, force=True, timestamp="20260802T120000")

    backup = tmp_path / "target.backup-20260802T120000"
    assert report["backup_path"] == str(backup)
    assert (backup / "SKILL.md").read_text(encoding="utf-8") == "old"
    assert (target / "SKILL.md").read_text(encoding="utf-8") == "new"


def test_doctor_reports_runtime_status_without_secret_values(tmp_path: Path) -> None:
    doctor = _load_script("环境诊断.py", "editorial_doctor")
    repo = tmp_path / "OpenMontage"
    (repo / "pipeline_defs").mkdir(parents=True)
    (repo / "remotion-composer").mkdir()
    (repo / "AGENT_GUIDE.md").write_text("guide", encoding="utf-8")
    (repo / "pipeline_defs" / "hybrid.yaml").write_text("name: hybrid", encoding="utf-8")
    (repo / "remotion-composer" / "package.json").write_text("{}", encoding="utf-8")

    commands = {"node": "C:/bin/node.exe", "ffmpeg": "C:/bin/ffmpeg.exe", "ffprobe": None}
    provider_summary = {
        "composition_runtimes": {"ffmpeg": True, "remotion": True, "hyperframes": False},
        "capabilities": [{"name": "video_generation", "configured": 1, "total": 3}],
        "setup_offers": [{"env_var": "SECRET_KEY", "configured": True, "value": "do-not-leak"}],
        "runtime_warnings": [],
    }

    report = doctor.diagnose(
        openmontage_path=repo,
        target_path=tmp_path,
        which=lambda command: commands.get(command),
        provider_summary=provider_summary,
    )

    assert report["status"] == "degraded"
    assert report["checks"]["openmontage"]["status"] == "passed"
    assert report["checks"]["ffprobe"]["status"] == "blocked"
    assert report["checks"]["hyperframes"]["status"] == "degraded"
    assert "do-not-leak" not in str(report)
    assert "SECRET_KEY" in str(report)
