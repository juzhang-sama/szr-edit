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
      anchor: {src: ""},
      inserts: [],
      captions: [],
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
