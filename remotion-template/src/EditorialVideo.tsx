import React from "react";
import {AbsoluteFill, Sequence, useCurrentFrame, useVideoConfig} from "remotion";
import type {EditorialProps, Insert} from "./types";
import {sceneOpacity} from "./motion";
import {AnchorStage} from "./components/AnchorStage";
import {BrandOutro} from "./components/BrandOutro";
import {CaptionCard} from "./components/CaptionCard";
import {InsertLayout} from "./components/InsertLayouts";
import {MainToPipMotion} from "./components/MainToPipMotion";
import {SourceMarkCover} from "./components/SourceMarkCover";
import {TimedInsertMedia} from "./components/TimedInsertMedia";

const InsertScene: React.FC<{anchorSrc: string; insert: Insert}> = ({anchorSrc, insert}) => {
  const frame = useCurrentFrame();
  const {fps, width} = useVideoConfig();
  const transitionFrames = Math.max(1, Math.round(insert.transitionSeconds * fps));
  const totalFrames = Math.max(1, Math.round((insert.renderEndSeconds - insert.renderStartSeconds) * fps));
  const pip = insert.mainState === "pip_right"
    ? {x: width - 212, y: 62, width: 172, height: 306}
    : {x: 40, y: 62, width: 172, height: 306};
  return (
    <AbsoluteFill style={{opacity: sceneOpacity(frame, totalFrames, transitionFrames)}}>
      <InsertLayout insert={insert}><TimedInsertMedia insert={insert} /></InsertLayout>
      {insert.mainState.startsWith("pip") ? (
        <MainToPipMotion transitionFrames={transitionFrames} pip={pip}>
          <AnchorStage src={anchorSrc} />
        </MainToPipMotion>
      ) : insert.mainState === "fullscreen" ? <AnchorStage src={anchorSrc} /> : null}
    </AbsoluteFill>
  );
};

export const EditorialVideo: React.FC<EditorialProps> = (props) => {
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{backgroundColor: "#f7f4ee"}}>
      <AnchorStage src={props.anchor.src} />
      {props.inserts.map((insert) => {
        const from = Math.round(insert.renderStartSeconds * fps);
        const duration = Math.max(1, Math.round((insert.renderEndSeconds - insert.renderStartSeconds) * fps));
        return <Sequence key={`${insert.assetId}-${from}`} from={from} durationInFrames={duration}><InsertScene anchorSrc={props.anchor.src} insert={insert} /></Sequence>;
      })}
      {props.sourceMarkCover ? <SourceMarkCover {...props.sourceMarkCover} /> : null}
      {props.outro ? (
        <Sequence from={Math.round(props.outro.startSeconds * fps)}>
          <BrandOutro brandName={props.outro.brandName} tagline={props.outro.tagline} />
        </Sequence>
      ) : null}
      <CaptionCard captions={props.captions} />
    </AbsoluteFill>
  );
};
