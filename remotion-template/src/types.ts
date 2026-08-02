import {z} from "zod";

export const CaptionSchema = z.object({
  text: z.string(),
  startMs: z.number().nonnegative(),
  endMs: z.number().positive(),
  timestampMs: z.number().nullable(),
  confidence: z.number().nullable(),
  highlight: z.string().optional(),
});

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
});

export const HookPlanSchema = z.object({
  window: z.tuple([z.number().nonnegative(), z.number().positive()]),
  strategy: z.enum(["speaker_first", "insert_first", "title_first"]),
  visualChangeRequired: z.boolean(),
  firstVisualChangeSeconds: z.number().nonnegative(),
  reason: z.string(),
  title: z.string(),
});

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
});

export type EditorialProps = z.infer<typeof EditorialPropsSchema>;
export type Insert = z.infer<typeof InsertSchema>;
export type EditorialCaption = z.infer<typeof CaptionSchema>;
export type CaptionStyle = z.infer<typeof CaptionStyleSchema>;
