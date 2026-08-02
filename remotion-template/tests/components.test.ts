import assert from "node:assert/strict";
import {
  containedSize,
  crossfadeOpacity,
  mainToPipRect,
  mediaFrame,
  sceneOpacity,
  validateLayerOrder,
} from "../src/motion";


assert.deepEqual(containedSize(640, 360, 500, 700), {width: 500, height: 281.25});
assert.deepEqual(containedSize(320, 180, 500, 700), {width: 320, height: 180});

assert.deepEqual(crossfadeOpacity(0, 15), {outgoing: 1, incoming: 0});
assert.deepEqual(crossfadeOpacity(7.5, 15), {outgoing: 0.5, incoming: 0.5});
assert.deepEqual(crossfadeOpacity(15, 15), {outgoing: 0, incoming: 1});
assert.equal(sceneOpacity(0, 90, 15), 0);
assert.equal(sceneOpacity(15, 90, 15), 1);
assert.equal(sceneOpacity(75, 90, 15), 1);
assert.equal(sceneOpacity(90, 90, 15), 0);

const start = mainToPipRect(0, 20, {width: 720, height: 1280}, {x: 500, y: 70, width: 172, height: 306});
const end = mainToPipRect(20, 20, {width: 720, height: 1280}, {x: 500, y: 70, width: 172, height: 306});
assert.deepEqual(start, {x: 0, y: 0, width: 720, height: 1280});
assert.deepEqual(end, {x: 500, y: 70, width: 172, height: 306});

assert.equal(mediaFrame(-4, 30, 90, 8, 7), 30);
assert.equal(mediaFrame(80, 30, 90, 8, 7), 89);

assert.deepEqual(validateLayerOrder(["anchor", "insert", "explanation", "captions"]), []);
assert.match(validateLayerOrder(["captions", "insert"])[0], /captions/);

console.log("component motion tests passed");
