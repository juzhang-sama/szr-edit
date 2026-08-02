import React from "react";
import {AbsoluteFill, Sequence, useVideoConfig} from "remotion";
import type {CaptionStyle, EditorialCaption} from "../types";

const Line: React.FC<{caption: EditorialCaption; style: CaptionStyle}> = ({caption, style}) => {
  const parts = caption.highlight ? caption.text.split(caption.highlight) : [caption.text];
  return (
    <div
      style={{
        maxWidth: "86%",
        padding: "13px 22px 15px",
        borderRadius: 16,
        backgroundColor: style.backgroundColor,
        color: style.textColor,
        fontFamily: `${style.fontFamily}, SimHei, 'Microsoft YaHei', sans-serif`,
        fontSize: style.fontSize,
        fontWeight: 600,
        lineHeight: 1.35,
        textAlign: "center",
        whiteSpace: "pre-wrap",
        overflowWrap: "anywhere",
        boxShadow: "0 8px 24px rgba(0,0,0,0.18)",
      }}
    >
      {caption.highlight && parts.length === 2 ? (
        <>{parts[0]}<span style={{color: style.highlightColor}}>{caption.highlight}</span>{parts[1]}</>
      ) : caption.text}
    </div>
  );
};

export const CaptionCard: React.FC<{captions: EditorialCaption[]; style: CaptionStyle}> = ({captions, style}) => {
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{justifyContent: "flex-end", alignItems: "center", paddingBottom: style.bottomMargin, pointerEvents: "none"}}>
      {captions.map((caption, index) => {
        const from = Math.round((caption.startMs / 1000) * fps);
        const duration = Math.max(1, Math.round(((caption.endMs - caption.startMs) / 1000) * fps));
        return <Sequence key={`${caption.startMs}-${index}`} from={from} durationInFrames={duration}><Line caption={caption} style={style} /></Sequence>;
      })}
    </AbsoluteFill>
  );
};
