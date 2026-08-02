import React from "react";
import {AbsoluteFill, useCurrentFrame} from "remotion";
import {crossfadeOpacity} from "../motion";

export const CrossfadePair: React.FC<{outgoing: React.ReactNode; incoming: React.ReactNode; durationInFrames: number}> = ({
  outgoing,
  incoming,
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const opacity = crossfadeOpacity(frame, durationInFrames);
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{opacity: opacity.outgoing}}>{outgoing}</AbsoluteFill>
      <AbsoluteFill style={{opacity: opacity.incoming}}>{incoming}</AbsoluteFill>
    </AbsoluteFill>
  );
};

