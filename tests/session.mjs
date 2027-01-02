import assert from "node:assert/strict";
import { ShalletteSession } from "../src/session/collect.sys.mjs";

const tab = (url, data = {}) => ({ entries: [{ url }], ...data });
const a = tab("https://test.invalid/a");
const b = tab("https://test.invalid/b");
const split = tab("about:home", { splitViewId: "right" });
const real = tab("https://test.invalid/c", { zenSyncId: "x" });
const active = { ...real, _zenIsActiveTab: true };
const blank = tab("about:blank", { zenSyncId: "x", _zenIsActiveTab: true });
const hidden = tab("https://test.invalid/private");
const windows = [
  ...["isPrivate", "isPopup", "isTaskbarTab", "isZenUnsynced"].map(
    key => ({ [key]: true, tabs: [hidden] })
  ),
  null, {}, { tabs: [null, blank, a, b, split] },
  { tabs: [real, tab("about:blank"), tab("about:newtab"), tab("about:home"),
           tab("about:privatebrowsing"), { ...b, zenIsEmpty: true }, {}] },
];
assert.equal(ShalletteSession.backend, "javascript");
assert.deepEqual(ShalletteSession.collect(windows), [real, a, b, split]);
windows.push({ tabs: [active, blank, real] });
assert.equal(ShalletteSession.collect(windows)[0], active);
assert.deepEqual(ShalletteSession.collect([]), []);
assert.deepEqual(ShalletteSession.collect([{ tabs: [blank] }]), [blank]);
assert.deepEqual(ShalletteSession.collect([{ tabs: [a, a] }]), [a, a]);
const grouped = { ...real, zenIsEmpty: true, groupId: "group" };
assert.deepEqual(ShalletteSession.collect([{ tabs: [grouped] }]), [grouped]);
console.log("PASS JavaScript fallback, privacy, anonymous tabs, groups and split views");
