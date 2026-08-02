import React from "react";
import {AbsoluteFill, Sequence, useCurrentFrame, useVideoConfig} from "remotion";
import type {EditorialProps, Insert} from "./types";
import {buildContinuityGroups, buildFullscreenRanges, insertOpacityAtFrame, pipAmountAtFrame, responsivePipRect} from "./motion";
import {AnchorStage} from "./components/AnchorStage";
import {BrandOutro} from "./components/BrandOutro";
import {CaptionCard} from "./components/CaptionCard";
import {InsertLayout} from "./components/InsertLayouts";
import {MainToPipMotion} from "./components/MainToPipMotion";
import {SourceMarkCover} from "./components/SourceMarkCover";
import {TimedInsertMedia} from "./components/TimedInsertMedia";

const InsertScene: React.FC<{insert: Insert; index: number; inserts: Insert[]; captionSafeArea: number}> = ({insert, index, inserts, captionSafeArea}) => {
  const localFrame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const startFrame = Math.round(insert.renderStartSeconds * fps);
  const globalFrame = startFrame + localFrame;
  const opacity = insertOpacityAtFrame(globalFrame, index, inserts, fps);
  return (
    <AbsoluteFill style={{opacity}}>
      <InsertLayout insert={insert} captionSafeArea={captionSafeArea}>
        {(box) => <TimedInsertMedia insert={insert} boxWidth={box.width} boxHeight={box.height} />}
      </InsertLayout>
    </AbsoluteFill>
  );
};

const AnchorContinuityLayer: React.FC<{src: string; group: ReturnType<typeof buildContinuityGroups>[number]}> = ({src, group}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const durationFrames = Math.max(1, Math.round((group.endSeconds - group.startSeconds) * fps));
  const enterFrames = Math.max(1, Math.round(group.pipEnterSeconds * fps));
  const exitFrames = Math.max(1, Math.round(group.pipExitSeconds * fps));
  const exitStart = Math.max(enterFrames, durationFrames - exitFrames);
  const amount = pipAmountAtFrame(frame, enterFrames, exitStart, exitFrames);
  const pip = responsivePipRect({width, height}, group.mainState === "pip_right" ? "pip_right" : "pip_left");
  return (
    <MainToPipMotion transitionFrames={enterFrames} pip={pip} amount={amount}>
      <AnchorStage src={src} trimBefore={Math.round(group.startSeconds * fps)} />
    </MainToPipMotion>
  );
};

export const EditorialVideo: React.FC<EditorialProps> = (props) => {
  const {fps} = useVideoConfig();
  const continuityGroups = buildContinuityGroups(props.inserts, 0.5);
  const fullscreenRanges = buildFullscreenRanges(props.inserts);
  return (
    <AbsoluteFill style={{backgroundColor: "#f7f4ee"}}>
      <AnchorStage src={props.anchor.src} />
      {props.inserts.map((insert, index) => {
        const from = Math.round(insert.renderStartSeconds * fps);
        const duration = Math.max(1, Math.round((insert.renderEndSeconds - insert.renderStartSeconds) * fps));
        return (
          <Sequence key={`${insert.assetId}-${from}`} from={from} durationInFrames={duration}>
            <InsertScene insert={insert} index={index} inserts={props.inserts} captionSafeArea={props.captionStyle.safeAreaHeight} />
          </Sequence>
        );
      })}
      {continuityGroups.map((group) => {
        const from = Math.round(group.startSeconds * fps);
        const duration = Math.max(1, Math.round((group.endSeconds - group.startSeconds) * fps));
        return (
          <Sequence key={`${group.visualChapter}-${from}`} from={from} durationInFrames={duration}>
            <AnchorContinuityLayer src={props.anchor.src} group={group} />
          </Sequence>
        );
      })}
      {fullscreenRanges.map((range) => {
        const from = Math.round(range.startSeconds * fps);
        const duration = Math.max(1, Math.round((range.endSeconds - range.startSeconds) * fps));
        return (
          <Sequence key={`fullscreen-${range.assetId}-${from}`} from={from} durationInFrames={duration}>
            <AnchorStage src={props.anchor.src} trimBefore={from} />
          </Sequence>
        );
      })}
      {props.hookPlan.strategy === "title_first" && props.hookPlan.title ? (
        <Sequence from={0} durationInFrames={Math.round(props.hookPlan.window[1] * fps)}>
          <AbsoluteFill style={{justifyContent: "center", alignItems: "center", padding: 70, pointerEvents: "none"}}>
            <div style={{fontFamily: "SimHei, sans-serif", fontSize: 46, fontWeight: 700, color: "#25231f", textAlign: "center"}}>
              {props.hookPlan.title}
            </div>
          </AbsoluteFill>
        </Sequence>
      ) : null}
      {props.sourceMarkCover ? <SourceMarkCover {...props.sourceMarkCover} /> : null}
      {props.outro ? (
        <Sequence from={Math.round(props.outro.startSeconds * fps)}>
          <BrandOutro brandName={props.outro.brandName} tagline={props.outro.tagline} />
        </Sequence>
      ) : null}
      <CaptionCard captions={props.captions} style={props.captionStyle} />
    </AbsoluteFill>
  );
};
