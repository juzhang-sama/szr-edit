export type Size = {width: number; height: number};
export type Rect = {x: number; y: number; width: number; height: number};
export type LayoutGeometry = {media: Rect; copyBottom: number};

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

export const noUpscaleMediaStyle = (
  sourceWidth: number,
  sourceHeight: number,
  boxWidth: number,
  boxHeight: number,
) => ({...containedSize(sourceWidth, sourceHeight, boxWidth, boxHeight), objectFit: "contain" as const});

export const captionSafeHeight = (style: {fontSize: number; maxLines: number; bottomMargin: number}) =>
  Math.ceil(style.bottomMargin + style.maxLines * style.fontSize * 1.35 + 28);

export const responsivePipRect = (canvas: Size, side: "pip_left" | "pip_right"): Rect => {
  const rawWidth = Math.min(canvas.width * 0.24, canvas.height * 0.3 * 9 / 16);
  const width = Math.round(rawWidth);
  const height = Math.ceil(rawWidth * 16 / 9);
  const marginX = Math.round(canvas.width * 0.0556);
  const y = Math.round(canvas.height * 0.0477);
  return {x: side === "pip_right" ? canvas.width - marginX - width : marginX, y, width, height};
};

export const responsiveTypography = (canvas: Size) => ({
  title: Math.max(18, Math.round(canvas.width * 34 / 720)),
  body: Math.max(16, Math.round(canvas.width * 25 / 720)),
});

export const responsivePipChrome = (canvas: Size) => ({
  border: Math.max(1, Math.round(canvas.width * 3 / 720)),
  radius: Math.max(8, Math.round(canvas.width * 20 / 720)),
});

export const responsiveLayout = (canvas: Size, layout: "portrait" | "landscape" | "brand_evidence", safeHeight: number): LayoutGeometry => {
  const top = Math.max(24, Math.round(canvas.height * 0.045));
  const margin = Math.max(24, Math.round(canvas.width * 0.08));
  const copyBottom = safeHeight + Math.max(20, Math.round(canvas.height * 0.02));
  if (layout === "brand_evidence") {
    const bottom = copyBottom;
    return {media: {x: margin, y: top, width: Math.max(1, canvas.width - margin * 2), height: Math.max(1, canvas.height - top - bottom)}, copyBottom};
  }
  if (layout === "portrait") {
    const right = Math.max(margin, Math.round(canvas.width * 0.42));
    const bottom = safeHeight + Math.max(80, Math.round(canvas.height * 0.115));
    return {media: {x: margin, y: top, width: Math.max(1, canvas.width - margin - right), height: Math.max(1, canvas.height - top - bottom)}, copyBottom};
  }
  const bottom = safeHeight + Math.max(80, Math.round(canvas.height * 0.1125));
  return {media: {x: margin, y: top, width: Math.max(1, canvas.width - margin * 2), height: Math.max(1, canvas.height - top - bottom)}, copyBottom};
};

export const crossfadeOpacity = (frame: number, durationInFrames: number) => {
  const incoming = durationInFrames <= 0 ? 1 : clamp(frame / durationInFrames, 0, 1);
  return {outgoing: 1 - incoming, incoming};
};

export const crossfadeWeightsAtFrame = (frame: number, startFrame: number, endFrame: number) =>
  crossfadeOpacity(frame - startFrame, Math.max(0, endFrame - startFrame));

type TransitionInsert = {
  renderStartSeconds: number;
  renderEndSeconds: number;
  timelineStartSeconds: number;
  timelineEndSeconds: number;
  transitionSeconds: number;
  transitionType: "crossfade" | "fade_through_anchor";
};

export const insertOpacityAtFrame = (globalFrame: number, index: number, inserts: TransitionInsert[], fps: number) => {
  const insert = inserts[index];
  const start = insert.renderStartSeconds * fps;
  const end = insert.renderEndSeconds * fps;
  if (globalFrame < start || globalFrame > end) return 0;
  const transitionFrames = Math.round(insert.transitionSeconds * fps);
  let opacity = transitionFrames <= 0 ? 1 : sceneOpacity(globalFrame - start, end - start, transitionFrames);
  const previous = inserts[index - 1];
  if (previous) {
    const overlapStart = start;
    const overlapEnd = insert.transitionType === "fade_through_anchor"
      ? previous.renderEndSeconds * fps
      : Math.min(previous.renderEndSeconds * fps, start + transitionFrames);
    if (overlapEnd > overlapStart && globalFrame <= overlapEnd) {
      if (insert.transitionType === "crossfade") {
        opacity = crossfadeWeightsAtFrame(globalFrame, overlapStart, overlapEnd).incoming;
      } else {
        const pivot = (overlapStart + previous.renderEndSeconds * fps) / 2;
        opacity = globalFrame <= pivot ? 0 : clamp((globalFrame - pivot) / Math.max(1, previous.renderEndSeconds * fps - pivot), 0, 1);
      }
    }
  }
  const next = inserts[index + 1];
  if (next) {
    const overlapStart = next.renderStartSeconds * fps;
    const overlapEnd = next.transitionType === "fade_through_anchor"
      ? end
      : Math.min(end, overlapStart + next.transitionSeconds * fps);
    if (overlapEnd > overlapStart && globalFrame >= overlapStart) {
      if (next.transitionType === "crossfade") {
        opacity = 1;
      } else {
        const pivot = (overlapStart + end) / 2;
        opacity = globalFrame <= pivot ? 1 - clamp((globalFrame - overlapStart) / Math.max(1, pivot - overlapStart), 0, 1) : 0;
      }
    }
  }
  return opacity;
};

export const pipAmountAtFrame = (
  frame: number,
  enterFrames: number,
  exitStartFrame: number,
  exitFrames: number,
) => {
  if (frame < enterFrames) return clamp(frame / Math.max(1, enterFrames), 0, 1);
  if (frame <= exitStartFrame) return 1;
  return 1 - clamp((frame - exitStartFrame) / Math.max(1, exitFrames), 0, 1);
};

type ContinuityInsert = {
  visualChapter: string;
  mainState: string;
  renderStartSeconds: number;
  renderEndSeconds: number;
  pipEnterSeconds: number;
  pipExitSeconds: number;
};

export type ContinuityGroup = {
  visualChapter: string;
  mainState: string;
  startSeconds: number;
  endSeconds: number;
  pipEnterSeconds: number;
  pipExitSeconds: number;
};

export const buildFullscreenRanges = (inserts: Array<{assetId: string; mainState: string; renderStartSeconds: number; renderEndSeconds: number}>) =>
  inserts
    .filter((insert) => insert.mainState === "fullscreen")
    .map((insert) => ({assetId: insert.assetId, startSeconds: insert.renderStartSeconds, endSeconds: insert.renderEndSeconds}));

export const buildContinuityGroups = (inserts: ContinuityInsert[], maximumGapSeconds: number): ContinuityGroup[] => {
  const groups: ContinuityGroup[] = [];
  const protectedRanges = inserts
    .filter((item) => !item.mainState.startsWith("pip"))
    .map((item) => [item.renderStartSeconds, item.renderEndSeconds] as const)
    .sort((left, right) => left[0] - right[0]);
  const candidates = inserts
    .filter((item) => item.mainState.startsWith("pip"))
    .flatMap((insert) => {
      let segments: Array<[number, number]> = [[insert.renderStartSeconds, insert.renderEndSeconds]];
      for (const [protectedStart, protectedEnd] of protectedRanges) {
        segments = segments.flatMap(([start, end]) => {
          if (protectedEnd <= start || protectedStart >= end) return [[start, end]];
          const result: Array<[number, number]> = [];
          if (start < protectedStart) result.push([start, protectedStart]);
          if (protectedEnd < end) result.push([protectedEnd, end]);
          return result;
        });
      }
      return segments.map(([start, end]) => ({insert, start, end}));
    })
    .sort((left, right) => left.start - right.start);
  for (const candidate of candidates) {
    const {insert, start, end} = candidate;
    const previous = groups.at(-1);
    const overlapsPrevious = previous ? start < previous.endSeconds : false;
    const protectionBetween = previous
      ? protectedRanges.some(([protectedStart, protectedEnd]) => protectedStart < start && protectedEnd > previous.endSeconds)
      : false;
    if (
      previous &&
      previous.mainState === insert.mainState &&
      !protectionBetween &&
      (overlapsPrevious || (
        previous.visualChapter === insert.visualChapter &&
        start - previous.endSeconds <= maximumGapSeconds
      ))
    ) {
      previous.endSeconds = Math.max(previous.endSeconds, end);
      previous.pipExitSeconds = insert.pipExitSeconds;
    } else {
      groups.push({
        visualChapter: insert.visualChapter,
        mainState: insert.mainState,
        startSeconds: start,
        endSeconds: end,
        pipEnterSeconds: insert.pipEnterSeconds,
        pipExitSeconds: insert.pipExitSeconds,
      });
    }
  }
  return groups;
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

export const mainToPipRectAtAmount = (amount: number, canvas: Size, pip: Rect): Rect => {
  const ease = 1 - Math.pow(1 - clamp(amount, 0, 1), 3);
  return {
    x: pip.x * ease,
    y: pip.y * ease,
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
