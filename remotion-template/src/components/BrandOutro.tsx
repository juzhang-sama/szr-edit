import React from "react";
import {AbsoluteFill} from "remotion";

export const BrandOutro: React.FC<{brandName: string; tagline?: string}> = ({brandName, tagline}) => (
  <AbsoluteFill style={{backgroundColor: "#f7f1e4", justifyContent: "center", alignItems: "center", color: "#25231f"}}>
    <div style={{fontFamily: "Arial, SimHei, sans-serif", fontSize: 52, fontWeight: 800}}>{brandName}</div>
    {tagline ? <div style={{fontFamily: "Arial, 'Microsoft YaHei', sans-serif", fontSize: 25, marginTop: 16, color: "#6a6256"}}>{tagline}</div> : null}
  </AbsoluteFill>
);

