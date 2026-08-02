import React from "react";

export const SourceMarkCover: React.FC<{x: number; y: number; width: number; height: number; color: string}> = (props) => (
  <div
    style={{
      position: "absolute",
      left: props.x,
      top: props.y,
      width: props.width,
      height: props.height,
      borderRadius: 10,
      backgroundColor: props.color,
    }}
  />
);

