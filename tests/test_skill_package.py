from pathlib import Path

import yaml


SKILL_ROOT = Path(__file__).resolve().parents[1]


def _read_skill() -> tuple[dict, str]:
    path = SKILL_ROOT / "SKILL.md"
    assert path.exists(), "SKILL.md must exist"
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n")
    _, frontmatter, body = text.split("---", 2)
    return yaml.safe_load(frontmatter), body


def test_skill_has_valid_identity_and_required_routing_terms() -> None:
    frontmatter, body = _read_skill()

    assert frontmatter == {
        "name": "szr-edit",
        "description": frontmatter["description"],
    }
    assert "口播" in frontmatter["description"]
    assert "本地素材" in frontmatter["description"]

    for required in (
        "hybrid",
        "workflow_contract.json",
        "protect_complete",
        "proposal_only_not_called",
        "Remotion",
        "FFmpeg",
        "awaiting_human",
    ):
        assert required in body


def test_skill_links_directly_to_each_workflow() -> None:
    _, body = _read_skill()

    for filename in (
        "素材分析工作流.md",
        "口播语义匹配工作流.md",
        "节奏决策工作流.md",
        "确认门工作流.md",
        "渲染验收工作流.md",
    ):
        assert f"workflows/{filename}" in body


def test_openai_metadata_uses_short_skill_name() -> None:
    metadata = yaml.safe_load((SKILL_ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8"))
    assert metadata["interface"]["display_name"] == "SZR Edit"
    assert "$szr-edit" in metadata["interface"]["default_prompt"]
