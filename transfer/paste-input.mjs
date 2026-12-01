// Replay the shipped plugin entry point with an offline host and capture its status chip.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { setImmediate } from 'node:timers/promises';
import vm from 'node:vm';

const before = '1a132ab280da93d9fb7f8323f0f60d9fda3f1e37';
const after = '9d173cb43323d33908317f1eaa9e3787840f549e';
const repo = process.argv[2];
if (!repo) throw new Error('Usage: node transfer/paste-input.mjs PATH_TO_GIT_REPO');

function element() {
  return {
    attributes: {}, children: [], style: {}, dataset: {},
    appendChild(child) { this.children.push(child); },
    setAttribute(key, value) { this.attributes[key] = value; },
    addEventListener() {},
  };
}

async function run(source, scenario) {
  const body = element();
  const calls = [];
  let plugin;
  const document = {
    body, head: element(), createElement: element, querySelector: () => null,
    querySelectorAll: () => [], addEventListener() {},
  };
  const context = {
    window: { __ModuleLoader__: { load(module) { plugin = module.factory(() => ({})); } } },
    document, localStorage: { getItem: () => null, setItem() {} },
    MutationObserver: class { observe() {} }, setInterval() {}, AbortSignal,
    async fetch(url) {
      calls.push(url);
      if (scenario === 'offline') throw new TypeError('Network unavailable');
      return { ok: false, status: 403 };
    },
  };
  vm.runInNewContext(source, context);
  plugin.apply({ get: () => ({}), effect() {}, inject() {} });
  await setImmediate();
  const chip = body.children.find(item => item.attributes['data-update-chip'] === 'dsh-paste-input');
  assert.ok(chip, 'no version-check status chip');
  assert.equal(calls.length, 2, 'expected both version sources');
  return { calls, message: chip.children[0].textContent, title: chip.attributes.title };
}

const records = [];
for (const sha of [before, after]) {
  const source = execFileSync('git', ['-C', repo, 'show', sha + ':lib/client.js'], { encoding: 'utf8' });
  for (const scenario of ['refused', 'offline']) {
    const result = await run(source, scenario);
    const required = scenario === 'refused' ? '拒绝' : '网络不可达';
    const passed = result.message.includes(required);
    records.push({ sha, scenario, ...result, passed });
    assert.equal(passed, sha === after || scenario === 'offline');
  }
}
console.log(JSON.stringify(records, null, 2));
