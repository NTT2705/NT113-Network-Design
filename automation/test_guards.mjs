// Mocked safety tests ONLY. Does not import sky or communicate with Windows GUI.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import {createPoc} from './supervised_poc.mjs';

const root = path.resolve('D:/NT113_Workspace');
let windows, inputs, currentText;
const main = {id: 1, app: 'PacketTracer.exe', title: 'Cisco Packet Tracer - NT113_AUTOMATION_POC.pkt'};
const router = {id: 2, app: main.app, title: 'BR1-E'};
const pc = {id: 3, app: main.app, title: 'BR1-PC10'};
const sky = {
  list_windows: async () => windows,
  get_window_state: async ({window}) => ({window, accessibility: {tree: 'Mock CLI/fields', focused_element: 'Mock CLI focus'}, screenshots: []}),
  type_text: async ({text}) => { inputs++; currentText = text; },
  press_key: async () => { inputs++; },
  set_value: async () => { inputs++; },
};
async function fresh() { windows = [main, router, pc]; inputs = 0; return createPoc(sky, root); }
const arm = p => p.arm('USER_APPROVED_TEST_ONLY_AND_PATH_VERIFIED');
let count = 0;
async function test(name, run) { await run(); count++; console.log('MOCK PASS: ' + name); }
await test('disarmed rejects inputs', async () => { const p = await fresh(); await assert.rejects(p.pressReturn('Mock CLI focus')); assert.equal(inputs, 0); });
await test('wrong test document rejected', async () => { const p = await fresh(); windows = [{...main, title: 'HQ_Baseline.pkt'}]; await assert.rejects(arm(p)); });
await test('ambiguous test documents rejected', async () => { const p = await fresh(); windows.push({...main,id:4}); await assert.rejects(arm(p)); });
await test('other HQ document rejected', async () => { const p = await fresh(); windows.push({...main,id:4,title:'HQ_Baseline.pkt'}); await assert.rejects(arm(p)); });
await test('HQ device and early PC rejected', async () => { const p = await fresh(); await arm(p); await assert.rejects(p.selectDevice('HQ-C1')); await arm(p); await assert.rejects(p.selectDevice('BR1-PC10')); assert.equal(inputs,0); });
await test('device rename after observation rejected', async () => { const p = await fresh(); await arm(p); await p.selectDevice('BR1-E'); windows = [main,{...router,title:'HQ-E'}]; await assert.rejects(p.typeLine('C1',0,'Mock CLI focus')); assert.equal(inputs,0); });
await test('incorrect focus rejected', async () => { const p = await fresh(); await arm(p); await p.selectDevice('BR1-E'); await assert.rejects(p.typeLine('C1',0,'wrong focus')); assert.equal(inputs,0); });
await test('single-line input with separate Enter', async () => { const p = await fresh(); await arm(p); await p.selectDevice('BR1-E'); await p.typeLine('C1',0,'Mock CLI focus'); assert.equal(inputs,1); assert.equal(currentText,'configure terminal'); await p.pressReturn('Mock CLI focus'); assert.equal(inputs,2); p.stop(); await assert.rejects(p.typeLine('C1',1,'Mock CLI focus')); assert.equal(inputs,2); });
await test('PC fields gated after router review', async () => { const p = await fresh(); await arm(p); p.enablePcStage('BR1-E_VERIFIED_SUCCESS_WITH_REAL_OUTPUT'); await p.selectDevice('BR1-PC10'); await p.setPcField('ip',1); assert.equal(inputs,1); await assert.rejects(p.typeLine('C1',0,'Mock CLI focus')); });
await test('emergency STOP blocks next action', async () => {
  const stop = path.join(root,'automation/STOP');
  // Exclusive create: never remove a STOP file belonging to the user.
  const p = await fresh(); await arm(p); await p.selectDevice('BR1-E');
  await fs.writeFile(stop,'MOCK TEST ONLY',{flag:'wx'});
  try { await assert.rejects(p.typeLine('C1',0,'Mock CLI focus')); assert.equal(inputs,0); }
  finally { await fs.unlink(stop); }
});
console.log(`RESULT: ${count} mocked safety cases passed; ZERO real GUI actions. Not a Packet Tracer test.`);
