import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_material_analysis_workflow_covers_evidence_and_display_limits() -> None:
    text = (ROOT / "workflows" / "素材分析工作流.md").read_text(encoding="utf-8")
    for term in (
        "完整口播",
        "主讲人",
        "未知人物",
        "Logo",
        "门头",
        "品牌证据",
        "场景边界",
        "代表帧",
        "source_in",
        "source_out",
        "no-upscale",
        "transcript.json",
        "identity_map.json",
        "asset_catalog.json",
    ):
        assert term in text


def test_semantic_workflow_requires_reasons_and_rejected_alternatives() -> None:
    text = (ROOT / "workflows" / "口播语义匹配工作流.md").read_text(encoding="utf-8")
    for classification in (
        "direct_match",
        "weak_match",
        "visual_gap",
        "speaker_priority",
        "brand_evidence_required",
    ):
        assert classification in text
    assert "选择理由" in text
    assert "rejected_alternatives" in text
    assert "semantic_match.json" in text


def test_brand_story_fixture_keeps_identity_and_brand_rules() -> None:
    fixture = json.loads((ROOT / "tests" / "fixtures" / "品牌故事分析样例.json").read_text(encoding="utf-8"))

    assert fixture["identity_rules"]["unknown_person"] == "do_not_identify_as_named_person"
    assert fixture["semantic_examples"][0]["classification"] == "speaker_priority"
    assert fixture["semantic_examples"][1]["classification"] == "brand_evidence_required"
    assert fixture["semantic_examples"][1]["selected_asset"] == "real-store-signage"

