import React from "react";
import {Composition} from "remotion";
import {EditorialVideo} from "./EditorialVideo";
import {EditorialPropsSchema} from "./types";

export const RemotionRoot: React.FC = () => (
  <Composition
    id="EditorialTalkingHead"
    component={EditorialVideo}
    width={720}
    height={1280}
    fps={30}
    durationInFrames={1800}
    schema={EditorialPropsSchema}
    defaultProps={{
      width: 720,
      height: 1280,
      fps: 30,
      durationSeconds: 60,
      hookPlan: {window: [0, 3], strategy: "speaker_first", visualChangeRequired: false, firstVisualChangeSeconds: 3, reason: "默认主讲人开场", title: ""},
      anchor: {src: ""},
      inserts: [],
      captions: [],
      captionStyle: {fontFamily: "SimHei", fontSize: 28, maxCharsPerLine: 14, maxLines: 2, bottomMargin: 92, backgroundColor: "rgba(24,22,19,0.82)", textColor: "#ffffff", highlightColor: "#f4c95d", safeAreaHeight: 196},
      inputVersions: {},
    }}
    calculateMetadata={({props}) => ({
      width: props.width,
      height: props.height,
      fps: props.fps,
      durationInFrames: Math.ceil(props.durationSeconds * props.fps),
    })}
  />
);
