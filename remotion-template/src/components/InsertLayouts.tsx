import React from "react";
import {AbsoluteFill, useVideoConfig} from "remotion";
import type {Insert} from "../types";

const copy = (insert: Insert) => (
  <div style={{color: "#25231f", fontFamily: "Arial, 'Microsoft YaHei', sans-serif"}}>
    {insert.title ? <div style={{fontSize: 34, fontWeight: 700, marginBottom: 12}}>{insert.title}</div> : null}
    {insert.explanation ? <div style={{fontSize: 25, lineHeight: 1.45, color: "#625e55"}}>{insert.explanation}</div> : null}
  </div>
);

type MediaBox = {width: number; height: number};

export const InsertLayout: React.FC<{insert: Insert; children: (box: MediaBox) => React.ReactNode}> = ({insert, children}) => {
  const {width, height} = useVideoConfig();
  const brand = insert.layout === "brand_evidence";
  const portrait = insert.layout === "portrait";
  const mediaBox = brand
    ? {width: width - 116, height: height - 248}
    : portrait
      ? {width: width - 358, height: height - 335}
      : {width: width - 104, height: height - 428};
  return (
    <AbsoluteFill style={{backgroundColor: "#f4f0e8", padding: brand ? 58 : 48}}>
      <div
        style={{
          position: "absolute",
          inset: brand ? "58px 58px 190px" : portrait ? "90px 300px 245px 58px" : "88px 52px 340px",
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
        <div style={{position: "absolute", left: 58, right: portrait ? 56 : 58, bottom: 215}}>{copy(insert)}</div>
      ) : null}
    </AbsoluteFill>
  );
};
