import React from "react";
import {Video} from "@remotion/media";
import {Freeze, Img, Sequence, staticFile, useVideoConfig} from "remotion";
import type {Insert} from "../types";
import {noUpscaleMediaStyle} from "../motion";

export const TimedInsertMedia: React.FC<{insert: Insert; boxWidth: number; boxHeight: number}> = ({insert, boxWidth, boxHeight}) => {
  const {fps} = useVideoConfig();
  const style: React.CSSProperties = noUpscaleMediaStyle(
    insert.sourceWidth,
    insert.sourceHeight,
    boxWidth,
    boxHeight,
  );
  if (insert.mediaType === "image") {
    return <Img src={staticFile(insert.src)} style={style} />;
  }
  const sourceStart = Math.round(insert.sourceInSeconds * fps);
  const sourceEnd = Math.round(insert.sourceOutSeconds * fps);
  const contentFrames = Math.max(1, sourceEnd - sourceStart);
  return (
    <>
      {insert.holdFirstFrames > 0 ? (
        <Sequence durationInFrames={insert.holdFirstFrames}>
          <Freeze frame={0}>
            <Video src={staticFile(insert.src)} muted trimBefore={sourceStart} trimAfter={sourceEnd} style={style} />
          </Freeze>
        </Sequence>
      ) : null}
      <Sequence from={insert.holdFirstFrames} durationInFrames={contentFrames}>
        <Video src={staticFile(insert.src)} muted trimBefore={sourceStart} trimAfter={sourceEnd} style={style} />
      </Sequence>
      {insert.holdLastFrames > 0 ? (
        <Sequence from={insert.holdFirstFrames + contentFrames} durationInFrames={insert.holdLastFrames}>
          <Freeze frame={contentFrames - 1}>
            <Video src={staticFile(insert.src)} muted trimBefore={sourceStart} trimAfter={sourceEnd} style={style} />
          </Freeze>
        </Sequence>
      ) : null}
    </>
  );
};
