export type Size = {width: number; height: number};
export type Rect = {x: number; y: number; width: number; height: number};

const clamp = (value: number, minimum: number, maximum: number) =>
  Math.min(maximum, Math.max(minimum, value));

export const containedSize = (
  sourceWidth: number,
  sourceHeight: number,
  boxWidth: number,
  boxHeight: number,
): Size => {
  const scale = Math.min(1, boxWidth / sourceWidth, boxHeight / sourceHeight);
  return {width: sourceWidth * scale, height: sourceHeight * scale};
};

export const crossfadeOpacity = (frame: number, durationInFrames: number) => {
  const incoming = durationInFrames <= 0 ? 1 : clamp(frame / durationInFrames, 0, 1);
  return {outgoing: 1 - incoming, incoming};
};

export const sceneOpacity = (frame: number, totalFrames: number, transitionFrames: number) => {
  if (transitionFrames <= 0) return 1;
  const entry = clamp(frame / transitionFrames, 0, 1);
  const exit = clamp((totalFrames - frame) / transitionFrames, 0, 1);
  return Math.min(entry, exit);
};

export const mainToPipRect = (
  frame: number,
  durationInFrames: number,
  canvas: Size,
  pip: Rect,
): Rect => {
  const progress = durationInFrames <= 0 ? 1 : clamp(frame / durationInFrames, 0, 1);
  const ease = 1 - Math.pow(1 - progress, 3);
  return {
    x: canvas.width * 0 + (pip.x - 0) * ease,
    y: canvas.height * 0 + (pip.y - 0) * ease,
    width: canvas.width + (pip.width - canvas.width) * ease,
    height: canvas.height + (pip.height - canvas.height) * ease,
  };
};

export const mediaFrame = (
  localFrame: number,
  sourceStartFrame: number,
  sourceEndFrame: number,
  holdFirstFrames: number,
  _holdLastFrames: number,
) => {
  const playableFrames = Math.max(1, sourceEndFrame - sourceStartFrame);
  const offset = clamp(localFrame - holdFirstFrames, 0, playableFrames - 1);
  return sourceStartFrame + offset;
};

const LAYERS = ["anchor", "insert", "explanation", "source-mark-cover", "captions"];

export const validateLayerOrder = (layers: string[]): string[] => {
  const errors: string[] = [];
  if (layers.includes("captions") && layers.at(-1) !== "captions") {
    errors.push("captions must be the top-most visual layer");
  }
  for (let index = 1; index < layers.length; index++) {
    if (LAYERS.indexOf(layers[index]) < LAYERS.indexOf(layers[index - 1])) {
      errors.push(`layer ${layers[index]} is below ${layers[index - 1]}`);
    }
  }
  return errors;
};
