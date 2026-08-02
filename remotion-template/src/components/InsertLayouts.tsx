import React from "react";
import {AbsoluteFill, useVideoConfig} from "remotion";
import type {Insert} from "../types";
import {responsiveLayout, responsiveTypography} from "../motion";

const copy = (insert: Insert, typography: {title: number; body: number}) => (
  <div style={{color: "#25231f", fontFamily: "Arial, 'Microsoft YaHei', sans-serif"}}>
    {insert.title ? <div style={{fontSize: typography.title, fontWeight: 700, marginBottom: 12}}>{insert.title}</div> : null}
    {insert.explanation ? <div style={{fontSize: typography.body, lineHeight: 1.45, color: "#625e55"}}>{insert.explanation}</div> : null}
  </div>
);

type MediaBox = {width: number; height: number};

export const InsertLayout: React.FC<{insert: Insert; captionSafeArea: number; children: (box: MediaBox) => React.ReactNode}> = ({insert, captionSafeArea, children}) => {
  const {width, height} = useVideoConfig();
  const brand = insert.layout === "brand_evidence";
  const geometry = responsiveLayout({width, height}, insert.layout, captionSafeArea);
  const typography = responsiveTypography({width, height});
  const mediaBox = {width: geometry.media.width, height: geometry.media.height};
  return (
    <AbsoluteFill style={{backgroundColor: "#f4f0e8"}}>
      <div
        style={{
          position: "absolute",
          left: geometry.media.x,
          top: geometry.media.y,
          width: geometry.media.width,
          height: geometry.media.height,
          backgroundColor: "#fffdf8",
          border: "1px solid rgba(92,82,64,0.16)",
          borderRadius: 28,
          boxShadow: "0 22px 60px rgba(65,54,38,0.13)",
          overflow: "hidden",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        {children(mediaBox)}
      </div>
      {!brand && (insert.title || insert.explanation) ? (
        <div style={{position: "absolute", left: Math.max(24, Math.round(width * 0.08)), right: Math.max(24, Math.round(width * 0.08)), bottom: geometry.copyBottom}}>{copy(insert, typography)}</div>
      ) : null}
    </AbsoluteFill>
  );
};
