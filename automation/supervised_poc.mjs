// Run ONLY inside the assistant's node_repl with @oai/sky, after explicit user permission.
// Import has no UI side effects. No loops, background inputs, fixed coordinates or auto-save.
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';

export async function createPoc(sky, root = 'D:/NT113_Workspace') {
  const dir = path.join(root, 'automation');
  const m = JSON.parse(await fs.readFile(path.join(dir, 'poc/manifest.json'), 'utf8'));
  let armed = false, main = null, target = null, state = null, observed = 0;
  let pcEnabled = false;
  const fail = message => { armed = false; state = null; throw new Error(message); };
  const hash = async name => crypto.createHash('sha256').update(await fs.readFile(path.join(root, name))).digest('hex');
  async function intact() {
    if (await hash(m.source) !== m.source_sha256 || await hash('planning/3cd_plan.json') !== m.plan_sha256)
      fail('Source changed; regenerate and review PoC.');
    const protectedFiles = JSON.parse(await fs.readFile(path.join(root, 'evidence/3cd_preservation.json'), 'utf8'));
    for (const [name, expected] of Object.entries(protectedFiles))
      if (await hash(name) !== expected) fail('Protected file changed: ' + name);
  }
  const isMain = w => String(w.title || '').includes(m.test_file) && /packet.?tracer/i.test(w.app + ' ' + w.title);
  async function guard() {
    if (!armed) fail('Disarmed: explicit user permission and arm() required.');
    if (await fs.stat(path.join(dir, 'STOP')).then(() => true, e => { if (e.code === 'ENOENT') return false; throw e; }))
      fail('Emergency STOP file present.');
    await intact();
    const windows = await sky.list_windows();
    const mains = windows.filter(isMain);
    if (mains.length !== 1 || mains[0].id !== main?.id || mains[0].app !== main?.app)
      fail('Test document window changed or is ambiguous.');
    const otherDocs = windows.filter(w => w.app === main.app && w.id !== main.id && /\.pk[ta]\b|Cisco Packet Tracer/i.test(w.title || ''));
    if (otherDocs.length) fail('Another Packet Tracer document is open.');
    const live = windows.find(w => w.id === target?.id && w.app === target?.app);
    if (!live || (live.id !== main.id && live.title !== target.title)) fail('Target device/window changed.');
    return live;
  }
  async function observe() {
    const live = await guard();
    state = await sky.get_window_state({window: live, include_screenshot: true, include_text: true});
    observed = Date.now();
    return state; // caller inspects screenshot/focus before a separate action call
  }
  async function act(fn, focusProof) {
    await guard();
    if (!state || Date.now() - observed > 30000) fail('Missing/stale observation; arm and observe again.');
    if (focusProof !== undefined && (!state.accessibility?.focused_element || focusProof !== state.accessibility.focused_element))
      fail('Focus not verified from the latest observation.');
    const old = state; state = null;
    try { await fn(old); return await observe(); }
    catch (e) { fail('Outcome unknown; do not retry blindly. ' + e.message); }
  }
  function requireDevice() {
    if (!target || target.id === main?.id) fail('Select the exact device window before entering text.');
  }
  return {
    manifest: m,
    // User must save a NEW empty test document at m.test_path, with no HQ devices.
    // This acknowledgement is an operator check, not a substitute for user consent.
    async arm(ack) {
      if (ack !== 'USER_APPROVED_TEST_ONLY_AND_PATH_VERIFIED') fail('Approval/path acknowledgement missing.');
      await intact();
      const windows = await sky.list_windows();
      const candidates = windows.filter(isMain);
      if (candidates.length !== 1) fail('Exactly one test file window is required.');
      main = candidates[0]; target = main; armed = true;
      return await observe();
    },
    stop() { armed = false; state = null; },
    observe,
    async selectDevice(name) {
      await guard();
      if (name !== m.device && !(pcEnabled && name === m.pc.device)) fail('Device not allowed by one-device gate.');
      const matches = (await sky.list_windows()).filter(w => w.app === main.app && w.title === name);
      if (matches.length !== 1) fail('Open the named device first; exact title was not found uniquely.');
      target = matches[0]; state = null;
      return await observe();
    },
    async selectMain() { await guard(); target = main; state = null; return await observe(); },
    async clickElement(index) {
      return act(s => {
        if (!Number.isInteger(index) || !s.accessibility?.tree) fail('No observed UIA element.');
        return sky.click({window: s.window, element_index: index});
      });
    },
    async clickPoint(x, y) {
      return act(s => {
        if (!s.screenshots?.[0]?.id || !Number.isFinite(x) || !Number.isFinite(y)) fail('No observed screenshot/point.');
        return sky.click({window: s.window, screenshotId: s.screenshots[0].id, x, y});
      });
    },
    // Fallback to CLI if Merge fails: ONE literal line, then Return in a separate call.
    // Caller must verify correct CLI tab and prompt before each action. No blind batch paste.
    async typeLine(group, index, focusProof) {
      requireDevice();
      const groups = target.title === m.device ? {...m.phases, checks: m.router_checks, bootstrap: ['no', 'enable']} : {checks: m.pc_checks};
      const text = groups[group]?.[index];
      if (typeof focusProof !== 'string' || typeof text !== 'string' || /[\r\n]/.test(text)) fail('Invalid line/focus.');
      return act(s => sky.type_text({window: s.window, text}), focusProof);
    },
    async pressReturn(focusProof) {
      requireDevice();
      if (typeof focusProof !== 'string') fail('Focus proof required.');
      return act(s => sky.press_key({window: s.window, key: 'Return'}), focusProof);
    },
    enablePcStage(ack) {
      if (!armed || ack !== 'BR1-E_VERIFIED_SUCCESS_WITH_REAL_OUTPUT') fail('Router PoC must succeed before PC trial.');
      pcEnabled = true;
    },
    async setPcField(field, index) {
      requireDevice();
      if (!pcEnabled || target.title !== m.pc.device || !['ip', 'mask', 'gateway'].includes(field)) fail('PC field not permitted.');
      return act(s => {
        if (!s.accessibility?.tree || !Number.isInteger(index)) fail('PC edit control not observed; use manual entry.');
        return sky.set_value({window: s.window, element_index: index, value: m.pc[field]});
      });
    },
    async capture(label) {
      if (!/^[A-Za-z0-9_-]{1,60}$/.test(label)) throw new Error('Unsafe evidence label');
      const s = await observe();
      const prefix = path.join(dir, 'evidence', Date.now() + '-' + label);
      await fs.mkdir(path.dirname(prefix), {recursive: true});
      await fs.writeFile(prefix + '.json', JSON.stringify({window: s.window, accessibility: s.accessibility, note: 'Raw UI observation; not an automatic PASS verdict'}, null, 2));
      for (const [i, shot] of (s.screenshots || []).entries()) {
        const parsed = /^data:image\/(png|jpeg);base64,(.+)$/s.exec(shot.url);
        if (parsed) await fs.writeFile(prefix + '-' + i + '.' + parsed[1], Buffer.from(parsed[2], 'base64'));
      }
      return prefix;
    }
  };
}
