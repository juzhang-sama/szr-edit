import React from "react";
import {useCurrentFrame, useVideoConfig} from "remotion";
import {mainToPipRect, mainToPipRectAtAmount, responsivePipChrome, type Rect} from "../motion";

export const MainToPipMotion: React.FC<{
  children: React.ReactNode;
  transitionFrames: number;
  pip: Rect;
  borderColor?: string;
  amount?: number;
}> = ({children, transitionFrames, pip, borderColor = "rgba(255,255,255,0.92)", amount}) => {
  const frame = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const chrome = responsivePipChrome({width, height});
  const chromeAmount = amount === undefined ? 1 : amount;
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
        borderRadius: chrome.radius * chromeAmount,
        border: `${chrome.border * chromeAmount}px solid ${borderColor}`,
        boxShadow: chromeAmount > 0.05 ? "0 16px 42px rgba(28,25,20,0.24)" : "none",
      }}
    >
      {children}
    </div>
  );
};
