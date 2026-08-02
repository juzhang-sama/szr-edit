import React from "react";
import {Video} from "@remotion/media";
import {AbsoluteFill, staticFile} from "remotion";

export const AnchorStage: React.FC<{src: string}> = ({src}) => (
  <AbsoluteFill style={{backgroundColor: "#f7f4ee"}}>
    {src ? <Video src={staticFile(src)} muted style={{width: "100%", height: "100%", objectFit: "contain"}} /> : null}
  </AbsoluteFill>
);
