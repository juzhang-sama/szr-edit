import assert from "node:assert/strict";
import {
  buildContinuityGroups,
  buildFullscreenRanges,
  containedSize,
  crossfadeWeightsAtFrame,
  crossfadeOpacity,
  noUpscaleMediaStyle,
  mainToPipRect,
  mediaFrame,
  insertOpacityAtFrame,
  responsiveLayout,
  responsivePipRect,
  responsiveTypography,
  responsivePipChrome,
  captionSafeHeight,
  pipAmountAtFrame,
  sceneOpacity,
  validateLayerOrder,
} from "../src/motion";
import {EditorialPropsSchema} from "../src/types";


assert.deepEqual(containedSize(640, 360, 500, 700), {width: 500, height: 281.25});
assert.deepEqual(containedSize(320, 180, 500, 700), {width: 320, height: 180});
assert.deepEqual(noUpscaleMediaStyle(320, 180, 500, 700), {
  width: 320,
  height: 180,
  objectFit: "contain",
});
assert.deepEqual(responsivePipRect({width: 720, height: 1280}, "pip_left"), {x: 40, y: 61, width: 173, height: 308});
assert.deepEqual(responsivePipRect({width: 1080, height: 1920}, "pip_right"), {x: 761, y: 92, width: 259, height: 461});
assert.deepEqual(responsivePipRect({width: 1920, height: 1080}, "pip_left"), {x: 107, y: 52, width: 182, height: 324});
assert.deepEqual(responsiveTypography({width: 720, height: 1280}), {title: 34, body: 25});
assert.deepEqual(responsiveTypography({width: 1080, height: 1920}), {title: 51, body: 38});
assert.deepEqual(responsivePipChrome({width: 720, height: 1280}), {border: 3, radius: 20});
assert.deepEqual(responsivePipChrome({width: 1080, height: 1920}), {border: 5, radius: 30});
assert.equal(captionSafeHeight({fontSize: 28, maxLines: 2, bottomMargin: 92}), 196);
const brandLayout = responsiveLayout({width: 720, height: 1280}, "brand_evidence", 196);
assert.ok(brandLayout.media.y + brandLayout.media.height <= 1280 - 220);
assert.ok(brandLayout.media.width > 0 && brandLayout.media.height > 0);

assert.deepEqual(crossfadeOpacity(0, 15), {outgoing: 1, incoming: 0});
assert.deepEqual(crossfadeOpacity(7.5, 15), {outgoing: 0.5, incoming: 0.5});
assert.deepEqual(crossfadeOpacity(15, 15), {outgoing: 0, incoming: 1});
assert.equal(sceneOpacity(0, 90, 15), 0);
assert.equal(sceneOpacity(15, 90, 15), 1);
assert.equal(sceneOpacity(75, 90, 15), 1);
assert.equal(sceneOpacity(90, 90, 15), 0);
assert.equal(insertOpacityAtFrame(0, 0, [{renderStartSeconds: 0, renderEndSeconds: 3, timelineStartSeconds: 0, timelineEndSeconds: 3, transitionSeconds: 0, transitionType: "crossfade"}], 30), 1);
const fadeScenes = [
  {renderStartSeconds: 0, renderEndSeconds: 3, timelineStartSeconds: 0, timelineEndSeconds: 2.5, transitionSeconds: 0.5, transitionType: "crossfade" as const},
  {renderStartSeconds: 2, renderEndSeconds: 5, timelineStartSeconds: 2.5, timelineEndSeconds: 5, transitionSeconds: 0.5, transitionType: "fade_through_anchor" as const},
];
assert.equal(insertOpacityAtFrame(67.5, 0, fadeScenes, 30), 0.5);
assert.equal(insertOpacityAtFrame(67.5, 1, fadeScenes, 30), 0);
assert.equal(insertOpacityAtFrame(75, 0, fadeScenes, 30), 0);
assert.equal(insertOpacityAtFrame(75, 1, fadeScenes, 30), 0);
assert.equal(insertOpacityAtFrame(82.5, 0, fadeScenes, 30), 0);
assert.equal(insertOpacityAtFrame(82.5, 1, fadeScenes, 30), 0.5);

const start = mainToPipRect(0, 20, {width: 720, height: 1280}, {x: 500, y: 70, width: 172, height: 306});
const end = mainToPipRect(20, 20, {width: 720, height: 1280}, {x: 500, y: 70, width: 172, height: 306});
assert.deepEqual(start, {x: 0, y: 0, width: 720, height: 1280});
assert.deepEqual(end, {x: 500, y: 70, width: 172, height: 306});

assert.equal(pipAmountAtFrame(0, 20, 80, 20), 0);
assert.equal(pipAmountAtFrame(20, 20, 80, 20), 1);
assert.equal(pipAmountAtFrame(80, 20, 80, 20), 1);
assert.equal(pipAmountAtFrame(90, 20, 80, 20), 0.5);
assert.equal(pipAmountAtFrame(100, 20, 80, 20), 0);

assert.deepEqual(crossfadeWeightsAtFrame(15, 10, 20), {outgoing: 0.5, incoming: 0.5});
assert.deepEqual(crossfadeWeightsAtFrame(10, 10, 20), {outgoing: 1, incoming: 0});
assert.deepEqual(crossfadeWeightsAtFrame(20, 10, 20), {outgoing: 0, incoming: 1});

assert.deepEqual(
  buildContinuityGroups([
    {visualChapter: "chapter", mainState: "pip_left", renderStartSeconds: 1, renderEndSeconds: 4, pipEnterSeconds: 0.7, pipExitSeconds: 0.6},
    {visualChapter: "chapter", mainState: "pip_left", renderStartSeconds: 4.2, renderEndSeconds: 8, pipEnterSeconds: 0.7, pipExitSeconds: 0.6},
    {visualChapter: "brand", mainState: "hidden", renderStartSeconds: 9, renderEndSeconds: 12, pipEnterSeconds: 0.7, pipExitSeconds: 0.6},
  ], 0.5),
  [{visualChapter: "chapter", mainState: "pip_left", startSeconds: 1, endSeconds: 8, pipEnterSeconds: 0.7, pipExitSeconds: 0.6}],
);
assert.deepEqual(
  buildFullscreenRanges([
    {assetId: "insert", mainState: "pip_left", renderStartSeconds: 1, renderEndSeconds: 3},
    {assetId: "return", mainState: "fullscreen", renderStartSeconds: 3, renderEndSeconds: 5},
  ]),
  [{assetId: "return", startSeconds: 3, endSeconds: 5}],
);

assert.deepEqual(
  buildContinuityGroups([
    {visualChapter: "brand", mainState: "hidden", renderStartSeconds: 1, renderEndSeconds: 5, pipEnterSeconds: 0.7, pipExitSeconds: 0.6},
    {visualChapter: "next", mainState: "pip_left", renderStartSeconds: 4.5, renderEndSeconds: 8, pipEnterSeconds: 0.7, pipExitSeconds: 0.6},
  ], 0.5),
  [{visualChapter: "next", mainState: "pip_left", startSeconds: 5, endSeconds: 8, pipEnterSeconds: 0.7, pipExitSeconds: 0.6}],
);

assert.deepEqual(
  buildContinuityGroups([
    {visualChapter: "first", mainState: "pip_left", renderStartSeconds: 1, renderEndSeconds: 5, pipEnterSeconds: 0.7, pipExitSeconds: 0.6},
    {visualChapter: "brand", mainState: "hidden", renderStartSeconds: 4.5, renderEndSeconds: 7, pipEnterSeconds: 0.7, pipExitSeconds: 0.6},
  ], 0.5),
  [{visualChapter: "first", mainState: "pip_left", startSeconds: 1, endSeconds: 4.5, pipEnterSeconds: 0.7, pipExitSeconds: 0.6}],
);

assert.deepEqual(
  buildContinuityGroups([
    {visualChapter: "second", mainState: "pip_left", renderStartSeconds: 4, renderEndSeconds: 8, pipEnterSeconds: 0.7, pipExitSeconds: 0.6},
    {visualChapter: "first", mainState: "pip_left", renderStartSeconds: 1, renderEndSeconds: 4.5, pipEnterSeconds: 0.7, pipExitSeconds: 0.6},
  ], 0.5),
  [{visualChapter: "first", mainState: "pip_left", startSeconds: 1, endSeconds: 8, pipEnterSeconds: 0.7, pipExitSeconds: 0.6}],
);

assert.equal(mediaFrame(-4, 30, 90, 8, 7), 30);
assert.equal(mediaFrame(80, 30, 90, 8, 7), 89);

assert.deepEqual(validateLayerOrder(["anchor", "insert", "explanation", "captions"]), []);
assert.match(validateLayerOrder(["captions", "insert"])[0], /captions/);

const directProps = {
  width: 720,
  height: 1280,
  fps: 30,
  durationSeconds: 3,
  hookPlan: {window: [0, 3] as [number, number], strategy: "title_first" as const, visualChangeRequired: false, firstVisualChangeSeconds: 3, reason: "test", title: ""},
  anchor: {src: "anchor.mp4"},
  inserts: [],
  captions: [{text: "ok", startMs: 0, endMs: 500, timestampMs: 0, confidence: 1}],
  captionStyle: {fontFamily: "SimHei", fontSize: 28, maxCharsPerLine: 14, maxLines: 2, bottomMargin: 92, backgroundColor: "#111", textColor: "#fff", highlightColor: "#fc0", safeAreaHeight: 196},
  inputVersions: {},
};
assert.equal(EditorialPropsSchema.safeParse(directProps).success, false);
assert.equal(EditorialPropsSchema.safeParse({...directProps, hookPlan: {...directProps.hookPlan, title: "标题"}, captions: [{text: "bad", startMs: 1000, endMs: 500, timestampMs: 1000, confidence: 1}]}).success, false);
assert.equal(EditorialPropsSchema.safeParse({...directProps, hookPlan: {...directProps.hookPlan, title: "标题"}, captionStyle: {...directProps.captionStyle, fontSize: 64, maxCharsPerLine: 30, safeAreaHeight: 293}}).success, false);
assert.equal(EditorialPropsSchema.safeParse({...directProps, hookPlan: {...directProps.hookPlan, title: "标题"}, captionStyle: {...directProps.captionStyle, safeAreaHeight: 1}}).success, false);

console.log("component motion tests passed");
