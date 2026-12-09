"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "metrics.js"), "utf8");

function createHarness(
  location = "https://app.example/number_search?type=number&value=2%2F3&id=private&name=private",
) {
  const componentListeners = new Map();
  const hostListeners = new Map();
  const storage = new Map();
  const scripts = [];
  const messages = [];
  const errors = [];
  const host = {
    location: new URL(location),
    sessionStorage: {
      getItem: key => storage.get(key) ?? null,
      setItem: (key, value) => storage.set(key, value),
      removeItem: key => storage.delete(key),
    },
    document: {
      referrer: "https://referrer.example/private/path?secret=1",
      addEventListener: (name, handler) => hostListeners.set(name, handler),
      removeEventListener: name => hostListeners.delete(name),
      querySelectorAll: () => [],
    },
    addEventListener: (name, handler) => hostListeners.set(name, handler),
    removeEventListener: name => hostListeners.delete(name),
    Element: class Element {},
  };
  host.history = {
    state: null,
    pushState(data, _unused, target) {
      this.state = data;
      if (target != null) host.location = new URL(target, host.location.href);
    },
    replaceState(data, _unused, target) {
      this.state = data;
      if (target != null) host.location = new URL(target, host.location.href);
    },
  };
  host.postMessage = message => messages.push(message);

  class MutationObserver {
    observe() {}
    disconnect() {}
  }
  host.MutationObserver = MutationObserver;

  const window = {
    parent: host,
    addEventListener: (name, handler) => componentListeners.set(name, handler),
  };
  const document = {
    head: { appendChild: script => scripts.push(script) },
    createElement: () => ({}),
  };
  vm.runInNewContext(source, {
    window,
    document,
    URL,
    Date,
    Set,
    Object,
    Array,
    encodeURIComponent,
    MutationObserver,
    console: { error: (...args) => errors.push(args) },
  });

  return {
    host,
    window,
    scripts,
    messages,
    errors,
    storage,
    render(args) {
      componentListeners.get("message")({
        source: host,
        origin: host.location.origin,
        data: { type: "streamlit:render", args },
      });
    },
    calls() {
      return (window.dataLayer || []).map(call => Array.from(call));
    },
  };
}

function args(events = [], overrides = {}) {
  return {
    measurement_id: "G-TEST123",
    base_url: "https://app.example/",
    paths: ["home", "number_search"],
    language: "en",
    events,
    ...overrides,
  };
}

test("sends only allowlisted page context and clips event values", () => {
  const harness = createHarness();
  harness.render(args([{
    id: "event-1",
    name: "app_search",
    long_value: "x".repeat(120),
  }]));

  const calls = harness.calls();
  const config = calls.find(call => call[0] === "config")[2];
  const event = calls.find(call => call[0] === "event" && call[1] === "app_search")[2];

  assert.deepEqual(
    harness.messages.map(message => message.type),
    ["streamlit:componentReady", "streamlit:setFrameHeight"],
  );
  assert.equal(config.send_page_view, false);
  assert.equal(
    config.page_location,
    "https://app.example/number_search?type=number&value=2%2F3",
  );
  assert.equal(config.page_referrer, "https://referrer.example/");
  assert.equal(event.page_location, config.page_location);
  assert.equal(event.id, undefined);
  assert.equal(event.name, undefined);
  assert.equal(event.long_value.length, 100);
  assert.equal(harness.scripts.length, 1);
});

test("fails closed for conflicting admin query values", () => {
  const harness = createHarness("https://app.example/?admin=false&admin=true");
  harness.render(args([{ id: "event-1", name: "app_search" }]));

  assert.equal(harness.storage.get("eitz_metrics_admin"), "true");
  assert.equal(harness.host.location.search, "?admin=true");
  assert.equal(harness.window["ga-disable-G-TEST123"], true);
  assert.equal(harness.window.dataLayer, undefined);
  assert.equal(harness.scripts.length, 0);
});

test("does not send analytics from the testing deployment", () => {
  const harness = createHarness("https://eitz-habina-testing.streamlit.app/");
  harness.render(args([], {
    base_url: "https://eitz-habina-testing.streamlit.app/",
  }));

  assert.equal(harness.window.dataLayer, undefined);
  assert.equal(harness.scripts.length, 0);
});

test("ignores duplicate event IDs across rerenders", () => {
  const harness = createHarness();
  const input = args([{ id: "event-1", name: "app_search" }]);
  harness.render(input);
  harness.render(input);

  const events = harness.calls().filter(call => call[0] === "event");
  assert.equal(events.filter(call => call[1] === "page_view").length, 1);
  assert.equal(events.filter(call => call[1] === "app_search").length, 1);
});

test("rejects malformed measurement IDs without loading the tag", () => {
  const harness = createHarness();
  harness.render(args([], { measurement_id: "invalid-id" }));

  assert.equal(harness.window.dataLayer, undefined);
  assert.equal(harness.scripts.length, 0);
  assert.equal(harness.errors.length, 1);
});
