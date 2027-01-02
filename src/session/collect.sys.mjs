// Ordinal positions and two flags cross the native boundary. URLs,
// window objects and sync IDs stay inside the privileged session store.
export const ShalletteSession = (() => {
  const native = typeof ChromeUtils !== "undefined" &&
    typeof ChromeUtils.selectShalletteTabs === "function";

  function fallback(words, tabs) {
    const selected = [];
    for (let i = 0; i < words.length; ++i) {
      const slot = words[i] >>> 2;
      const old = selected[slot];
      const rank = words[i] & 3;
      if (old === undefined || rank > (words[old] & 3) ||
          (rank === (words[old] & 3) && (rank & 1))) {
        selected[slot] = i;
      }
    }
    return selected.map(i => tabs[i]);
  }

  function hasHistory(tab) {
    const entries = tab.entries;
    if (!entries?.length) {
      return false;
    }
    if (entries.length > 1) {
      return true;
    }
    const url = entries[0]?.url;
    return !!url && url !== "about:blank" && url !== "about:privatebrowsing" &&
      (!!tab.splitViewId || (url !== "about:home" && url !== "about:newtab"));
  }

  function collect(windows) {
    const byId = new Map();
    const tabs = [];
    const words = [];
    let count = 0;
    for (const win of windows) {
      if (!win || win.isPrivate || win.isPopup || win.isTaskbarTab || win.isZenUnsynced) {
        continue;
      }
      for (const tab of win.tabs || []) {
        if (!tab || (tab.zenIsEmpty && !tab.groupId)) {
          continue;
        }
        const real = hasHistory(tab);
        const id = tab.zenSyncId;
        if (!id && !real) {
          continue;
        }
        // Each unassigned ID represents a separate tab. Giving all of them
        // the same Map key loses histories before sync assigns the IDs.
        let slot = id ? byId.get(id) : undefined;
        if (slot === undefined) {
          slot = count++;
          if (id) {
            byId.set(id, slot);
          }
        }
        tabs.push(tab);
        words.push(slot * 4 + (real ? 2 : 0) + (tab._zenIsActiveTab ? 1 : 0));
      }
    }
    if (count === tabs.length) {
      return tabs;
    }
    if (native && words.length <= (1 << 20)) {
      const selected = ChromeUtils.selectShalletteTabs(words);
      if (selected.length === count) {
        return selected.map(i => tabs[i]);
      }
    }
    return fallback(words, tabs);
  }

  return Object.freeze({
    collect,
    backend: native ? "rust" : "javascript",
  });
})();
