import {z} from "zod";
import {captionSafeHeight} from "./motion";

export const CaptionSchema = z.object({
  text: z.string(),
  startMs: z.number().nonnegative(),
  endMs: z.number().positive(),
  timestampMs: z.number().nullable(),
  confidence: z.number().nullable(),
  highlight: z.string().optional(),
}).refine((caption) => caption.endMs > caption.startMs, {message: "endMs must be greater than startMs"});

export const InsertSchema = z.object({
  assetId: z.string(),
  src: z.string(),
  mediaType: z.enum(["video", "image"]),
  sourceWidth: z.number().positive(),
  sourceHeight: z.number().positive(),
  sourceInSeconds: z.number().nonnegative(),
  sourceOutSeconds: z.number().positive(),
  renderStartSeconds: z.number().nonnegative(),
  renderEndSeconds: z.number().positive(),
  timelineStartSeconds: z.number().nonnegative(),
  timelineEndSeconds: z.number().positive(),
  transitionSeconds: z.number().nonnegative(),
  transitionType: z.enum(["crossfade", "fade_through_anchor"]),
  pipEnterSeconds: z.number().positive(),
  pipExitSeconds: z.number().positive(),
  visualChapter: z.string(),
  role: z.enum(["visual_only", "short_title", "full_explanation", "brand_evidence"]),
  holdFirstFrames: z.number().int().nonnegative().default(0),
  holdLastFrames: z.number().int().nonnegative().default(0),
  layout: z.enum(["portrait", "landscape", "brand_evidence"]),
  mainState: z.enum(["fullscreen", "pip_left", "pip_right", "hidden"]),
  editorialReason: z.string(),
  explanation: z.string(),
  title: z.string().optional(),
}).superRefine((insert, context) => {
  const title = insert.title?.trim() ?? "";
  const explanation = insert.explanation.trim();
  if (insert.role === "visual_only" && (title || explanation)) {
    context.addIssue({code: "custom", message: "visual_only must not contain title or explanation"});
  } else if (insert.role === "short_title" && (!title || explanation)) {
    context.addIssue({code: "custom", message: "short_title requires title and no explanation"});
  } else if (insert.role === "full_explanation" && !explanation) {
    context.addIssue({code: "custom", message: "full_explanation requires explanation"});
  } else if (insert.role === "brand_evidence" && (insert.mainState !== "hidden" || explanation)) {
    context.addIssue({code: "custom", message: "brand_evidence must hide anchor and explanation"});
  }
});

export const CaptionStyleSchema = z.object({
  fontFamily: z.string(),
  fontSize: z.number().positive(),
  maxCharsPerLine: z.number().int().positive(),
  maxLines: z.number().int().positive(),
  bottomMargin: z.number().nonnegative(),
  backgroundColor: z.string(),
  textColor: z.string(),
  highlightColor: z.string(),
  safeAreaHeight: z.number().positive(),
});

export const HookPlanSchema = z.object({
  window: z.tuple([z.number().nonnegative(), z.number().positive()]),
  strategy: z.enum(["speaker_first", "insert_first", "title_first"]),
  visualChangeRequired: z.boolean(),
  firstVisualChangeSeconds: z.number().nonnegative(),
  reason: z.string(),
  title: z.string(),
}).refine((hook) => hook.strategy !== "title_first" || hook.title.trim().length > 0, {message: "title_first requires title"});

export const EditorialPropsSchema = z.object({
  width: z.number().int().positive(),
  height: z.number().int().positive(),
  fps: z.number().positive(),
  durationSeconds: z.number().positive(),
  hookPlan: HookPlanSchema,
  anchor: z.object({src: z.string()}),
  inserts: z.array(InsertSchema),
  captions: z.array(CaptionSchema),
  captionStyle: CaptionStyleSchema,
  inputVersions: z.record(z.string(), z.unknown()).default({}),
  sourceMarkCover: z
    .object({x: z.number(), y: z.number(), width: z.number().positive(), height: z.number().positive(), color: z.string()})
    .optional(),
  outro: z.object({startSeconds: z.number().nonnegative(), brandName: z.string(), tagline: z.string().optional()}).optional(),
}).superRefine((props, context) => {
  let previousEnd = -1;
  for (const [index, caption] of props.captions.entries()) {
    const lines = caption.text.split(/\r?\n/);
    const visibleLength = caption.text.replace(/\s/g, "").length;
    if (lines.length > props.captionStyle.maxLines || visibleLength > props.captionStyle.maxCharsPerLine * props.captionStyle.maxLines) {
      context.addIssue({code: "custom", path: ["captions", index], message: "caption exceeds configured line capacity"});
    }
    if (lines.length > 1 && lines.some((line) => line.replace(/\s/g, "").length > props.captionStyle.maxCharsPerLine)) {
      context.addIssue({code: "custom", path: ["captions", index], message: "caption explicit line is too long"});
    }
    if (caption.endMs > props.durationSeconds * 1000) {
      context.addIssue({code: "custom", path: ["captions", index], message: "caption exceeds composition duration"});
    }
    if (caption.startMs < previousEnd) {
      context.addIssue({code: "custom", path: ["captions", index], message: "captions overlap"});
    }
    previousEnd = caption.endMs;
  }
  if (props.captionStyle.safeAreaHeight > props.height * 0.65) {
    context.addIssue({code: "custom", path: ["captionStyle", "safeAreaHeight"], message: "caption safe area is too tall for canvas"});
  }
  if (props.captionStyle.safeAreaHeight !== captionSafeHeight(props.captionStyle)) {
    context.addIssue({code: "custom", path: ["captionStyle", "safeAreaHeight"], message: "caption safe area must match derived geometry"});
  }
  const geometricCharsPerLine = Math.max(1, Math.floor((props.width * 0.86 - 44) / props.captionStyle.fontSize));
  if (props.captionStyle.maxCharsPerLine > geometricCharsPerLine) {
    context.addIssue({code: "custom", path: ["captionStyle", "maxCharsPerLine"], message: "caption line capacity exceeds canvas geometry"});
  }
});

export type EditorialProps = z.infer<typeof EditorialPropsSchema>;
export type Insert = z.infer<typeof InsertSchema>;
export type EditorialCaption = z.infer<typeof CaptionSchema>;
export type CaptionStyle = z.infer<typeof CaptionStyleSchema>;
