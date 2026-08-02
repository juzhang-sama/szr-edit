import React from "react";
import {useCurrentFrame, useVideoConfig} from "remotion";
import {mainToPipRect, mainToPipRectAtAmount, type Rect} from "../motion";

export const MainToPipMotion: React.FC<{
  children: React.ReactNode;
  transitionFrames: number;
  pip: Rect;
  borderColor?: string;
  amount?: number;
}> = ({children, transitionFrames, pip, borderColor = "rgba(255,255,255,0.92)", amount}) => {
  const frame = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const rect = amount === undefined
    ? mainToPipRect(frame, transitionFrames, {width, height}, pip)
    : mainToPipRectAtAmount(amount, {width, height}, pip);
  return (
    <div
      style={{
        position: "absolute",
        left: rect.x,
        top: rect.y,
        width: rect.width,
        height: rect.height,
        overflow: "hidden",
        borderRadius: 20,
        border: `3px solid ${borderColor}`,
        boxShadow: "0 16px 42px rgba(28,25,20,0.24)",
      }}
    >
      {children}
    </div>
  );
};
