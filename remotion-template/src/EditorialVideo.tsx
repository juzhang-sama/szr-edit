import React from "react";
import {AbsoluteFill, Sequence, useCurrentFrame, useVideoConfig} from "remotion";
import type {EditorialProps, Insert} from "./types";
import {buildContinuityGroups, crossfadeWeightsAtFrame, pipAmountAtFrame, sceneOpacity} from "./motion";
import {AnchorStage} from "./components/AnchorStage";
import {BrandOutro} from "./components/BrandOutro";
import {CaptionCard} from "./components/CaptionCard";
import {InsertLayout} from "./components/InsertLayouts";
import {MainToPipMotion} from "./components/MainToPipMotion";
import {SourceMarkCover} from "./components/SourceMarkCover";
import {TimedInsertMedia} from "./components/TimedInsertMedia";

const InsertScene: React.FC<{insert: Insert; previous?: Insert; next?: Insert}> = ({insert, previous, next}) => {
  const localFrame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const startFrame = Math.round(insert.renderStartSeconds * fps);
  const globalFrame = startFrame + localFrame;
  const totalFrames = Math.max(1, Math.round((insert.renderEndSeconds - insert.renderStartSeconds) * fps));
  const transitionFrames = Math.max(1, Math.round(insert.transitionSeconds * fps));
  let opacity = sceneOpacity(localFrame, totalFrames, transitionFrames);
  if (previous && insert.transitionType === "crossfade") {
    const overlapStart = startFrame;
    const overlapEnd = Math.round(Math.min(previous.renderEndSeconds, insert.renderStartSeconds + insert.transitionSeconds) * fps);
    if (overlapEnd > overlapStart && globalFrame <= overlapEnd) {
      opacity = crossfadeWeightsAtFrame(globalFrame, overlapStart, overlapEnd).incoming;
    }
  }
  if (next && next.transitionType === "crossfade") {
    const overlapStart = Math.round(next.renderStartSeconds * fps);
    const overlapEnd = Math.round(Math.min(insert.renderEndSeconds, next.renderStartSeconds + next.transitionSeconds) * fps);
    if (overlapEnd > overlapStart && globalFrame >= overlapStart) {
      // The incoming layer is composited above this fully opaque layer. Its alpha
      // implicitly gives this outgoing layer the complementary (1 - incoming) weight.
      opacity = 1;
    }
  }
  return (
    <AbsoluteFill style={{opacity}}>
      <InsertLayout insert={insert}>
        {(box) => <TimedInsertMedia insert={insert} boxWidth={box.width} boxHeight={box.height} />}
      </InsertLayout>
    </AbsoluteFill>
  );
};

const AnchorContinuityLayer: React.FC<{src: string; group: ReturnType<typeof buildContinuityGroups>[number]}> = ({src, group}) => {
  const frame = useCurrentFrame();
  const {fps, width} = useVideoConfig();
  const durationFrames = Math.max(1, Math.round((group.endSeconds - group.startSeconds) * fps));
  const enterFrames = Math.max(1, Math.round(group.pipEnterSeconds * fps));
  const exitFrames = Math.max(1, Math.round(group.pipExitSeconds * fps));
  const exitStart = Math.max(enterFrames, durationFrames - exitFrames);
  const amount = pipAmountAtFrame(frame, enterFrames, exitStart, exitFrames);
  const pip = group.mainState === "pip_right"
    ? {x: width - 212, y: 62, width: 172, height: 306}
    : {x: 40, y: 62, width: 172, height: 306};
  return (
    <MainToPipMotion transitionFrames={enterFrames} pip={pip} amount={amount}>
      <AnchorStage src={src} trimBefore={Math.round(group.startSeconds * fps)} />
    </MainToPipMotion>
  );
};

export const EditorialVideo: React.FC<EditorialProps> = (props) => {
  const {fps} = useVideoConfig();
  const continuityGroups = buildContinuityGroups(props.inserts, 0.5);
  return (
    <AbsoluteFill style={{backgroundColor: "#f7f4ee"}}>
      <AnchorStage src={props.anchor.src} />
      {props.inserts.map((insert, index) => {
        const from = Math.round(insert.renderStartSeconds * fps);
        const duration = Math.max(1, Math.round((insert.renderEndSeconds - insert.renderStartSeconds) * fps));
        return (
          <Sequence key={`${insert.assetId}-${from}`} from={from} durationInFrames={duration}>
            <InsertScene insert={insert} previous={props.inserts[index - 1]} next={props.inserts[index + 1]} />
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
