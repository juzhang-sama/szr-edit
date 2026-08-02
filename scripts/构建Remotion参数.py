from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import re
import shutil
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CAPTION_STYLE = {
    "font_family": "SimHei",
    "font_size": 28,
    "max_chars_per_line": 14,
    "max_lines": 2,
    "bottom_margin": 92,
    "background_color": "rgba(24,22,19,0.82)",
    "text_color": "#ffffff",
    "highlight_color": "#f4c95d",
}


def _camel_caption_style(style: dict[str, Any]) -> dict[str, Any]:
    result = {
        "fontFamily": style["font_family"],
        "fontSize": style["font_size"],
        "maxCharsPerLine": style["max_chars_per_line"],
        "maxLines": style["max_lines"],
        "bottomMargin": style["bottom_margin"],
        "backgroundColor": style["background_color"],
        "textColor": style["text_color"],
        "highlightColor": style["highlight_color"],
    }
    result["safeAreaHeight"] = math.ceil(
        result["bottomMargin"] + result["maxLines"] * result["fontSize"] * 1.35 + 28
    )
    return result


def _validate_captions(captions: list[dict[str, Any]], style: dict[str, Any], duration_seconds: float) -> None:
    capacity = style["maxCharsPerLine"] * style["maxLines"]
    previous_end = -1.0
    for index, caption in enumerate(captions):
        text = str(caption.get("text", ""))
        explicit_lines = text.splitlines() or [text]
        if len(explicit_lines) > style["maxLines"]:
            raise ValueError(f"字幕 {index} 行数超过 {style['maxLines']} 行上限")
        if "\n" in text and any(len(re.sub(r"\s+", "", line)) > style["maxCharsPerLine"] for line in explicit_lines):
            raise ValueError(f"字幕 {index} 单行超过 {style['maxCharsPerLine']} 字上限")
        visible_text = re.sub(r"\s+", "", text)
        if len(visible_text) > capacity:
            raise ValueError(f"字幕 {index} 超过 {style['maxLines']} 行 × {style['maxCharsPerLine']} 字上限，请先拆分")
        start = caption.get("startMs")
        end = caption.get("endMs")
        if not isinstance(start, (int, float)) or not isinstance(end, (int, float)) or start < 0 or end <= start:
            raise ValueError(f"字幕 {index} 时间必须满足 0 <= startMs < endMs")
        if end > duration_seconds * 1000 + 1e-6:
            raise ValueError(f"字幕 {index} 超出视频总时长")
        if start < previous_end - 1e-6:
            raise ValueError(f"字幕 {index} 与前一条字幕时间重叠")
        previous_end = end


def _load_validator():
    path = ROOT / "scripts" / "验证工件.py"
    spec = importlib.util.spec_from_file_location("editorial_artifact_validator", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载工件校验器：{path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _raise_validation(kind: str, data: dict[str, Any]) -> None:
    errors = _load_validator().validate_artifact(kind, data)
    if errors:
        raise ValueError(f"{kind}无效：" + "; ".join(errors))


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_stem(value: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-.")
    return stem or "asset"


def _stage_read_only(source: Path, destination: Path) -> None:
    source = source.resolve()
    if not source.is_file():
        raise FileNotFoundError(f"素材不存在：{source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        if destination.is_file() and _sha256(source) == _sha256(destination):
            return
        raise FileExistsError(f"暂存目标已存在且内容不同：{destination}")
    shutil.copy2(source, destination)


def build_props(
    *,
    contract: dict[str, Any],
    asset_catalog: dict[str, Any],
    rhythm_plan: dict[str, Any],
    captions: list[dict[str, Any]],
    anchor_path: Path | str,
    public_dir: Path | str,
    input_versions: dict[str, Any],
) -> dict[str, Any]:
    """Build deterministic Remotion props and stage source media without modifying it."""
    _raise_validation("工作流契约", contract)
    _raise_validation("素材盘点", asset_catalog)
    _raise_validation("节奏方案", rhythm_plan)

    anchor_source = Path(anchor_path)
    public_path = Path(public_dir)
    anchor_name = f"anchor-main{anchor_source.suffix.lower()}"
    _stage_read_only(anchor_source, public_path / anchor_name)

    assets = {asset["asset_id"]: asset for asset in asset_catalog["assets"]}
    caption_style = _camel_caption_style(contract.get("caption_style", DEFAULT_CAPTION_STYLE))
    if caption_style["safeAreaHeight"] > contract["target"]["height"] * 0.65:
        raise ValueError("字幕安全区占用超过画布高度的 65%，请降低字号、行数或底部边距")
    geometric_chars_per_line = max(
        1,
        math.floor((contract["target"]["width"] * 0.86 - 44) / caption_style["fontSize"]),
    )
    if caption_style["maxCharsPerLine"] > geometric_chars_per_line:
        raise ValueError(
            f"字幕单行配置超过当前画布与字号可容纳的 {geometric_chars_per_line} 字，请降低字号或每行字数"
        )
    _validate_captions(captions, caption_style, rhythm_plan["duration_seconds"])
    inserts: list[dict[str, Any]] = []
    for decision in rhythm_plan["decisions"]:
        asset_id = decision["asset_id"]
        if asset_id not in assets:
            raise ValueError(f"节奏方案引用了素材盘点中不存在的 asset_id：{asset_id}")
        asset = assets[asset_id]
        if asset["media_type"] not in {"video", "image"}:
            raise ValueError(f"贴片必须是视频或图片：{asset_id}")
        source = Path(asset["path"])
        staged_name = f"{_safe_stem(asset_id)}{source.suffix.lower()}"
        _stage_read_only(source, public_path / staged_name)
        source_window = decision["source_window"]
        timeline_window = decision["timeline_window"]
        render_window = decision["render_window"]
        if asset.get("brand_evidence"):
            if decision["role"] != "brand_evidence":
                raise ValueError(f"品牌证据 {asset_id} 的职责必须为 brand_evidence")
            if decision["layout"] != "brand_evidence" or decision["main_state"] != "hidden" or decision.get("display_copy"):
                raise ValueError(f"品牌证据 {asset_id} 必须完整展示：隐藏主素材小窗且不得叠加解释文案")
        fps = contract["target"]["fps"]
        hold_first = int(decision.get("hold_first_frames", 0))
        hold_last = int(decision.get("hold_last_frames", 0))
        render_frames = max(1, round((render_window[1] - render_window[0]) * fps))
        source_frames = max(1, round((source_window[1] - source_window[0]) * fps))
        missing_frames = max(0, render_frames - source_frames - hold_first - hold_last)
        hold_last += missing_frames
        inserts.append(
            {
                "assetId": asset_id,
                "src": staged_name,
                "mediaType": asset["media_type"],
                "sourceWidth": asset["width"],
                "sourceHeight": asset["height"],
                "sourceInSeconds": source_window[0],
                "sourceOutSeconds": source_window[1],
                "renderStartSeconds": render_window[0],
                "renderEndSeconds": render_window[1],
                "timelineStartSeconds": timeline_window[0],
                "timelineEndSeconds": timeline_window[1],
                "transitionSeconds": decision["transition_seconds"],
                "transitionType": decision["transition_type"],
                "pipEnterSeconds": decision["pip_enter_seconds"],
                "pipExitSeconds": decision["pip_exit_seconds"],
                "visualChapter": decision["visual_chapter"],
                "role": decision["role"],
                "holdFirstFrames": hold_first,
                "holdLastFrames": hold_last,
                "layout": decision["layout"],
                "mainState": decision["main_state"],
                "editorialReason": decision["reason"],
                "explanation": decision.get("display_copy", ""),
                "title": decision.get("title") or "",
            }
        )

    target = contract["target"]
    props = {
        "width": target["width"],
        "height": target["height"],
        "fps": target["fps"],
        "durationSeconds": rhythm_plan["duration_seconds"],
        "hookPlan": {
            "window": rhythm_plan["hook_plan"]["window"],
            "strategy": rhythm_plan["hook_plan"]["strategy"],
            "visualChangeRequired": rhythm_plan["hook_plan"]["visual_change_required"],
            "firstVisualChangeSeconds": rhythm_plan["hook_plan"]["first_visual_change_seconds"],
            "reason": rhythm_plan["hook_plan"]["reason"],
            "title": rhythm_plan["hook_plan"].get("title", ""),
        },
        "anchor": {"src": anchor_name},
        "inserts": inserts,
        "captions": captions,
        "captionStyle": caption_style,
        "inputVersions": input_versions,
    }
    _raise_validation("Remotion参数", props)
    return props


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="构建版本锁定的 Remotion 参数并只读暂存素材。")
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--asset-catalog", type=Path, required=True)
    parser.add_argument("--rhythm-plan", type=Path, required=True)
    parser.add_argument("--captions", type=Path, required=True)
    parser.add_argument("--anchor", type=Path, required=True)
    parser.add_argument("--public-dir", type=Path, required=True)
    parser.add_argument("--input-versions", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"输出已存在：{args.output}")
    props = build_props(
        contract=_read_json(args.contract),
        asset_catalog=_read_json(args.asset_catalog),
        rhythm_plan=_read_json(args.rhythm_plan),
        captions=_read_json(args.captions),
        anchor_path=args.anchor,
        public_dir=args.public_dir,
        input_versions=_read_json(args.input_versions),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(props, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
