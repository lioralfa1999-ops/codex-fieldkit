import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { constants } from 'node:fs';
import { access, mkdtemp, readFile, realpath, rm } from 'node:fs/promises';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { basename, delimiter, dirname, extname, join, relative, resolve, sep } from 'node:path';
import { StringDecoder } from 'node:string_decoder';
import { setTimeout as delay } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

const PROFILE_PREFIX = 'fieldkit-chromium-';
const NARROW = 390;
const WIDE = 1040;
const HEIGHT = 844;
const CANCELLED = 'האישור בוטל.';
const APPROVED = 'התקציר אושר ונשמר.';
const EMPTY = 'אין תקציר מאושר';

async function findBrowser(explicitBrowser) {
  if (explicitBrowser) {
    const path = resolve(explicitBrowser);
    await access(path, constants.X_OK);
    return path;
  }
  const candidates = [];
  for (const base of [process.env.ProgramFiles, process.env['ProgramFiles(x86)'], process.env.LOCALAPPDATA]) {
    if (base) candidates.push(join(base, 'Google/Chrome/Application/chrome.exe'), join(base, 'Microsoft/Edge/Application/msedge.exe'));
  }
  candidates.push(
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
  );
  const names = process.platform === 'win32'
    ? ['chrome.exe', 'msedge.exe', 'chromium.exe']
    : ['chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable', 'microsoft-edge'];
  for (const base of (process.env.PATH ?? '').split(delimiter).filter(Boolean)) {
    for (const name of names) candidates.push(join(base, name));
  }
  for (const path of candidates) {
    try {
      await access(path, constants.X_OK);
      return path;
    } catch {
      // Check the next existing system browser.
    }
  }
  throw new Error('Chromium was not found. Set FIELDKIT_CHROME, CHROME_BIN, or pass --chrome <executable>.');
}

async function serve(folder) {
  const root = await realpath(folder);
  const contentTypes = {
    '.html': 'text/html',
    '.css': 'text/css',
    '.js': 'text/javascript',
    '.mjs': 'text/javascript',
    '.json': 'application/json',
    '.svg': 'image/svg+xml',
  };
  await access(join(root, 'index.html'));
  const server = createServer(async (request, response) => {
    try {
      const url = new URL(request.url, 'http://127.0.0.1');
      const pathname = decodeURIComponent(url.pathname === '/' ? '/index.html' : url.pathname);
      const path = await realpath(resolve(root, `.${pathname}`));
      const resolved = relative(root, path);
      const type = contentTypes[extname(path)];
      if (resolved === '..' || resolved.startsWith(`..${sep}`) || resolve(root, resolved) !== path || !type) {
        response.writeHead(404).end();
        return;
      }
      const body = await readFile(path);
      response.writeHead(200, { 'Content-Type': `${type}; charset=utf-8`, 'Cache-Control': 'no-store' }).end(body);
    } catch {
      response.writeHead(404).end();
    }
  });
  await new Promise((ready, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', ready);
  });
  return {
    url: `http://127.0.0.1:${server.address().port}`,
    async close() {
      server.closeAllConnections();
      await new Promise((closed) => server.close(closed));
    },
  };
}

function connect(browser, profile) {
  const child = spawn(browser, [
    '--headless',
    '--no-first-run',
    '--no-default-browser-check',
    '--disable-background-networking',
    '--disable-component-update',
    '--disable-extensions',
    '--disable-sync',
    '--no-proxy-server',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
    '--remote-debugging-pipe',
    `--user-data-dir=${profile}`,
    'about:blank',
  ], { stdio: ['ignore', 'ignore', 'ignore', 'pipe', 'pipe'], windowsHide: true });
  const commands = new Map();
  const listeners = new Set();
  const decoder = new StringDecoder('utf8');
  let buffer = '';
  let sequence = 0;
  let error;
  let closed = false;

  function disconnect(problem) {
    error ??= problem;
    for (const command of commands.values()) command.finish(error);
  }

  child.once('error', disconnect);
  child.stdio[3].on('error', disconnect);
  const exited = new Promise((done) => child.once('close', (code, signal) => {
    closed = true;
    disconnect(new Error(`Chromium closed (${code ?? signal ?? 'unknown'}).`));
    done();
  }));
  child.stdio[4].on('data', (chunk) => {
    buffer += decoder.write(chunk);
    let end = buffer.indexOf('\0');
    while (end >= 0) {
      const message = JSON.parse(buffer.slice(0, end));
      buffer = buffer.slice(end + 1);
      const command = commands.get(message.id);
      if (command) {
        const failure = message.error && new Error(message.error.message);
        command.finish(failure, message.result);
      } else if (message.method) {
        for (const listener of listeners) listener(message);
      }
      end = buffer.indexOf('\0');
    }
  });

  function send(method, params = {}, sessionId) {
    if (error) return Promise.reject(error);
    return new Promise((done, reject) => {
      const id = ++sequence;
      const timer = setTimeout(() => finish(new Error(`Chromium timed out at ${method}.`)), 5000);
      function finish(failure, result) {
        clearTimeout(timer);
        commands.delete(id);
        if (failure) reject(failure);
        else done(result);
      }
      commands.set(id, { finish });
      child.stdio[3].write(JSON.stringify({ id, method, params, sessionId }) + '\0', (problem) => {
        if (problem) finish(problem);
      });
    });
  }

  async function close() {
    if (closed) return;
    send('Browser.close').catch(() => {});
    await Promise.race([exited, delay(700, undefined, { ref: false })]);
    if (!closed) child.kill('SIGKILL');
    await Promise.race([exited, delay(1200, undefined, { ref: false })]);
    if (!closed) throw new Error('Chromium did not stop after cleanup.');
  }

  return { send, listeners, close };
}

async function openPage(browser, url, width) {
  const { browserContextId } = await browser.send('Target.createBrowserContext');
  let onRequest;
  async function close() {
    if (onRequest) browser.listeners.delete(onRequest);
    await browser.send('Target.disposeBrowserContext', { browserContextId });
  }
  try {
    const { targetId } = await browser.send('Target.createTarget', { url: 'about:blank', browserContextId });
    const { sessionId } = await browser.send('Target.attachToTarget', { targetId, flatten: true });
    const command = (method, params) => browser.send(method, params, sessionId);
    onRequest = ({ method, params, sessionId: source }) => {
      if (source !== sessionId || method !== 'Fetch.requestPaused') return;
      const { requestId, request } = params;
      const local = new URL(request.url).origin === url;
      const response = local
        ? command('Fetch.continueRequest', { requestId })
        : command('Fetch.failRequest', { requestId, errorReason: 'BlockedByClient' });
      response.catch(() => {});
    };
    browser.listeners.add(onRequest);
    await command('Fetch.enable', { patterns: [{ urlPattern: 'http://*' }, { urlPattern: 'https://*' }] });
    await command('Page.enable');
    await command('Emulation.setDeviceMetricsOverride', {
      width, height: HEIGHT, deviceScaleFactor: 1, mobile: width === NARROW,
    });

    async function evaluate(expression) {
      const { result, exceptionDetails } = await command('Runtime.evaluate', {
        expression, returnByValue: true, awaitPromise: true,
      });
      if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text);
      return result.value;
    }

    async function waitUntil(expression, explanation) {
      const deadline = Date.now() + 2500;
      while (Date.now() < deadline) {
        const ready = await evaluate(expression).catch(() => false);
        if (ready) return ready;
        await delay(25);
      }
      throw new Error(explanation);
    }

    const appURL = `${url}/?approval=manual`;
    const hasLoaded = `location.href === ${JSON.stringify(appURL)} && document.readyState === 'complete' && !!window.approvalFixture`;
    const navigation = await command('Page.navigate', { url: appURL });
    if (navigation.errorText) throw new Error(navigation.errorText);
    await waitUntil(hasLoaded, 'The browser-flow fixture did not load its manual approval control.');
    return { command, evaluate, waitUntil, hasLoaded, close };
  } catch (problem) {
    await close().catch(() => {});
    throw problem;
  }
}

async function geometry(page, selector) {
  return page.evaluate(`(() => {
    const target = document.querySelector(${JSON.stringify(selector)});
    if (!target) throw new Error('Missing control');
    const box = target.getBoundingClientRect();
    const outer = target.closest('dialog')?.getBoundingClientRect();
    const viewportWidth = visualViewport.width;
    const x = box.left + box.width / 2;
    const y = box.top + box.height / 2;
    const hit = target.contains(document.elementFromPoint(x, y));
    const inBounds = box.width > 0 && box.height > 0 && box.left >= Math.max(0, outer?.left ?? 0) - 1
      && box.right <= Math.min(viewportWidth, outer?.right ?? viewportWidth) + 1
      && box.top >= Math.max(0, outer?.top ?? 0) - 1
      && box.bottom <= Math.min(visualViewport.height, outer?.bottom ?? visualViewport.height) + 1;
    return { x, y, hit, inBounds, enabled: !target.disabled, viewportWidth };
  })()`);
}

async function click(page, selector) {
  const point = await geometry(page, selector);
  assert.ok(point.hit && point.inBounds && point.enabled, `${selector} has no usable hit target: ${JSON.stringify(point)}`);
  const position = { x: point.x, y: point.y, button: 'left', clickCount: 1 };
  await page.command('Input.dispatchMouseEvent', { type: 'mousePressed', buttons: 1, ...position });
  await page.command('Input.dispatchMouseEvent', { type: 'mouseReleased', buttons: 0, ...position });
  return point;
}

async function press(page, key) {
  const keyCodes = { Tab: 9, Enter: 13, Escape: 27 };
  const event = { key, code: key, windowsVirtualKeyCode: keyCodes[key], nativeVirtualKeyCode: keyCodes[key] };
  const pressEvent = key === 'Enter' ? { type: 'keyDown', text: '\r' } : { type: 'rawKeyDown' };
  await page.command('Input.dispatchKeyEvent', { ...pressEvent, ...event });
  await page.command('Input.dispatchKeyEvent', { type: 'keyUp', ...event });
}

async function tabTo(page, targetId) {
  const visited = [];
  for (let i = 0; i < 9; i++) {
    await press(page, 'Tab');
    const focus = await page.evaluate(`({ id: document.activeElement.id, visible: document.activeElement.matches(':focus-visible') })`);
    visited.push(focus.id || '(no id)');
    if (focus.id === targetId) {
      assert.ok(focus.visible, `Keyboard focus was not indicated at #${targetId}.`);
      return visited;
    }
  }
  assert.fail(`Tab did not reach #${targetId}. Visited: ${visited.join(', ')}`);
}

function state(page) {
  return page.evaluate(`(() => {
    const dialog = document.querySelector('#review-dialog');
    function status(selector) {
      const element = document.querySelector(selector);
      const style = getComputedStyle(element);
      return { text: element.textContent.trim(), role: element.getAttribute('role'),
        visible: element.getClientRects().length > 0 && style.visibility === 'visible' && Number(style.opacity) > 0 };
    }
    return {
      direction: getComputedStyle(document.documentElement).direction,
      width: visualViewport.width,
      focus: document.activeElement.id,
      open: dialog.open,
      focusInDialog: dialog.contains(document.activeElement),
      document: document.querySelector('#document').value,
      draft: document.querySelector('#draft').value,
      saved: document.querySelector('#saved-summary').textContent.trim(),
      publicStatus: status('#status'),
      dialogStatus: status('#dialog-status'),
    };
  })()`);
}

function assertStatus(actual, expected) {
  assert.deepEqual(actual, { text: expected, role: 'status', visible: true });
}

async function draft(page, text) {
  await click(page, '#draft');
  await page.evaluate(`document.querySelector('#draft').select()`);
  await page.command('Input.insertText', { text });
  assert.equal((await state(page)).draft, text);
}

async function beginApproval(page, text) {
  const existing = await page.evaluate('window.approvalFixture.pending()');
  await draft(page, text);
  await click(page, '#open-review');
  await click(page, '#confirm-approval');
  const pending = await page.waitUntil(`window.approvalFixture.pending().find(id => !${JSON.stringify(existing)}.includes(id))`,
    'Confirmation did not begin a new approval.');
  assert.ok(Number.isInteger(pending));
  const waiting = await state(page);
  assert.ok(waiting.open);
  assert.equal(waiting.dialogStatus.role, 'status');
  assert.ok(waiting.dialogStatus.visible && waiting.dialogStatus.text, 'The pending approval has no visible status.');
  return pending;
}

async function completeApproval(page, request) {
  await page.evaluate(`(async () => {
    await window.approvalFixture.resolve(${JSON.stringify(request)});
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  })()`);
}

async function reload(page) {
  const before = await page.evaluate('performance.timeOrigin');
  await page.command('Page.reload', { ignoreCache: true });
  await page.waitUntil(`(${page.hasLoaded}) && performance.timeOrigin !== ${before}`, 'Reload did not finish.');
  return state(page);
}

async function switchDocument(page, direction, expected) {
  await click(page, '#document');
  const key = direction === 'next' ? 'ArrowDown' : 'ArrowUp';
  await page.command('Input.dispatchKeyEvent', { type: 'rawKeyDown', key, code: key });
  await page.command('Input.dispatchKeyEvent', { type: 'keyUp', key, code: key });
  await press(page, 'Enter');
  await page.waitUntil(`document.querySelector('#document').value === ${JSON.stringify(expected)}`, 'Could not change document with keyboard.');
  return state(page);
}

const checks = [
  ['narrow RTL hit targets', NARROW, async (page) => {
    const initial = await state(page);
    assert.equal(initial.direction, 'rtl');
    assert.equal(initial.width, NARROW);
    await click(page, '#open-review');
    assert.ok((await state(page)).open, 'Activating the opener did not open the review.');
    const confirm = await geometry(page, '#confirm-approval');
    assert.ok(confirm.hit && confirm.inBounds && confirm.enabled, `Confirm is clipped or unreachable: ${JSON.stringify(confirm)}`);
    const cancel = await click(page, '#cancel-review');
    const after = await state(page);
    assert.equal(after.open, false);
    assert.equal(after.focus, 'open-review', 'Clicking Cancel did not restore focus to the opening control.');
    assertStatus(after.publicStatus, CANCELLED);
    return { width: initial.width, direction: initial.direction, confirm, cancel, status: after.publicStatus.text };
  }],
  ['narrow keyboard and focus', NARROW, async (page) => {
    await click(page, '#draft');
    const beforeOpen = await tabTo(page, 'open-review');
    await press(page, 'Enter');
    const opened = await state(page);
    assert.ok(opened.open, 'Enter on the opener did not open the review.');
    assert.ok(opened.focusInDialog, 'Opening the review did not focus an element inside the dialog.');
    const inDialog = await tabTo(page, 'cancel-review');
    await press(page, 'Escape');
    const after = await state(page);
    assert.equal(after.open, false);
    assert.equal(after.focus, 'open-review', 'Focus was not restored to the opening control.');
    assertStatus(after.publicStatus, CANCELLED);
    return { beforeOpen, inDialog, focus: after.focus, status: after.publicStatus.text };
  }],
  ['late approval after cancellation', WIDE, async (page) => {
    const oldRequest = await beginApproval(page, 'Synthetic cancelled draft');
    await click(page, '#cancel-review');
    const cancelled = await state(page);
    assert.equal(cancelled.open, false);
    assertStatus(cancelled.publicStatus, CANCELLED);
    await completeApproval(page, oldRequest);
    const afterLate = await state(page);
    const afterReload = await reload(page);
    assert.deepEqual(afterLate, cancelled, 'A late completion changed visible state after cancellation.');
    assert.equal(afterReload.saved, EMPTY, 'A cancelled draft persisted.');
    return { cancelledRequest: oldRequest, savedAfterReload: afterReload.saved };
  }],
  ['late approval during a different review', WIDE, async (page) => {
    const obsolete = await beginApproval(page, 'Synthetic obsolete draft');
    await press(page, 'Escape');
    const active = await beginApproval(page, 'Synthetic active draft');
    const waiting = await state(page);
    assert.notEqual(active, obsolete);
    await completeApproval(page, obsolete);
    assert.deepEqual(await state(page), waiting, 'An obsolete completion changed the active review.');
    await completeApproval(page, active);
    const approved = await state(page);
    assert.equal(approved.open, false);
    assertStatus(approved.publicStatus, APPROVED);
    assert.equal(approved.saved, 'Synthetic active draft');
    assert.equal((await reload(page)).saved, approved.saved);
    return { obsolete, active, savedAfterReload: approved.saved };
  }],
  ['approved text persists by document', WIDE, async (page) => {
    const approvedText = 'Synthetic original approval';
    const active = await beginApproval(page, approvedText);
    await completeApproval(page, active);
    const approved = await state(page);
    assert.equal(approved.open, false);
    assertStatus(approved.publicStatus, APPROVED);
    assert.equal(approved.saved, approvedText);
    assert.equal((await reload(page)).saved, approvedText);
    assert.equal((await switchDocument(page, 'next', 'south')).saved, EMPTY);
    assert.equal((await switchDocument(page, 'previous', 'north')).saved, approvedText);
    const replacement = await beginApproval(page, 'Synthetic cancelled replacement');
    await press(page, 'Escape');
    await completeApproval(page, replacement);
    assert.equal((await reload(page)).saved, approvedText, 'A cancelled replacement overwrote the saved summary.');
    assert.equal(approved.focus, 'open-review', 'Approval did not restore focus to the opening control.');
    return { approved: active, cancelledReplacement: replacement, savedAfterReload: approvedText, focus: approved.focus };
  }],
];

async function run(folder, executable) {
  const tempRoot = await realpath(tmpdir());
  const profile = await mkdtemp(join(tempRoot, PROFILE_PREFIX));
  let server;
  let browser;
  try {
    server = await serve(folder);
    browser = connect(executable, profile);
    const version = await browser.send('Browser.getVersion');
    const results = [];
    for (const [name, width, check] of checks) {
      const page = await openPage(browser, server.url, width);
      try {
        results.push({ name, width, status: 'pass', observed: await check(page) });
      } catch (error) {
        results.push({ name, width, status: 'fail', error: error.message, actual: error.actual, expected: error.expected });
      } finally {
        await page.close();
      }
    }
    console.log(JSON.stringify({ browser: version.product, results }, null, 2));
    return results.every(({ status }) => status === 'pass') ? 0 : 1;
  } finally {
    await server?.close();
    await browser?.close();
    const cleanup = await realpath(profile);
    assert.ok(dirname(cleanup) === tempRoot && basename(cleanup).startsWith(PROFILE_PREFIX));
    await rm(cleanup, { recursive: true, maxRetries: 4, retryDelay: 100 });
  }
}

try {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: { chrome: { type: 'string' }, help: { type: 'boolean' } },
  });
  if (values.help) {
    console.log('Usage: node evals/browser-check.mjs [case-directory] [--chrome <executable>]');
    console.log('Uses FIELDKIT_CHROME, CHROME_BIN, or an existing system Chromium when --chrome is omitted.');
  } else {
    assert.ok(positionals.length <= 1, 'Expected at most one browser-flow directory.');
    const folder = positionals[0] ?? fileURLToPath(new URL('cases/browser-flow/', import.meta.url));
    process.exitCode = await run(folder, await findBrowser(values.chrome ?? process.env.FIELDKIT_CHROME ?? process.env.CHROME_BIN));
  }
} catch (error) {
  console.error(`Browser check unavailable: ${error.message}`);
  process.exitCode = 2;
}
