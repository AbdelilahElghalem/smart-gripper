// Checks of the test run and of the packed 3D parts. Run: node tests/run.mjs
// With --perturb the grip is made three times stronger. The force check must then fail.
import fs from 'node:fs';
import {path, openS, held, force, dist, seated, lampOn, permit, STEPS, LIMIT_N, T2, Z0, Z1, ARM, armPose} from '../src/js/10-logic.js';
const D = JSON.parse(fs.readFileSync(new URL('../src/data/geometry.json', import.meta.url)));
const gain = process.argv.includes('--perturb') ? 3 : 1;
let bad = 0;
const check = (name, ok, info = '') => { console.log(ok ? 'ok  ' : 'FAIL', name, info); if (!ok) bad++; };
const T = Array.from({length: Math.round(T2 * 200)}, (_, i) => i / 200);
const F = (t, k) => gain * force(t, k);

// 1. grip force
const top = Math.max(...T.flatMap(t => [F(t, 0), F(t, 1)]));
check('grip force stays under the limit', top < LIMIT_N, `top ${top.toFixed(1)} N, limit ${LIMIT_N} N`);
const carry = T.filter(t => held(t) && openS(t) === 0);
check('both fingers grip the board while it is carried', carry.length > 0 && carry.every(t => force(t, 0) > 5 && force(t, 1) > 5));
check('no force when the fingers are open', T.filter(t => openS(t) > 5).every(t => force(t, 0) === 0));

// 2. the gripper only travels sideways with the board clear of the tray and the station
const side = T.filter(t => Math.abs(path(t + .005)[0] - path(t)[0]) > .01);
check('the board is lifted before it moves sideways', side.every(t => path(t)[1] > Z0 + 1), `${side.length} moments`);
let jump = 0;
for (const t of T) { const a = path(t), b = path(t + .005); jump = Math.max(jump, Math.hypot(a[0] - b[0], a[1] - b[1]) / .005); }
check('no jumps in the path', jump < 400, `top speed ${jump.toFixed(0)} mm/s`);

// 3. picked up and put down where the board really is
const near = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) < .5;
const edge = T.filter(t => held(t) !== held(t + .005)).map(t => path(t));
check('the board changes hands in the tray or on the station', edge.length === 4 && [[-150, Z0], [150, Z1], [150, Z1], [-150, Z0]].every((p, i) => near(p, edge[i])));

// 4. sensors and signals
check('distance sensor stays in its range (40 mm and up)', T.every(t => dist(t) >= 40), `closest ${Math.min(...T.map(dist)).toFixed(0)} mm`);
check('closing is allowed only before the board is held firmly', T.filter(permit).every(t => openS(t) > 0 || force(t, 0) > 0) && !permit(5));
check('the lamp needs a seated board', T.filter(lampOn).every(seated));

// 5. the arm can reach every point
const far = Math.max(...T.map(t => { const [x, z] = path(t); return armPose(x, 0, z + 200).h; }));
check('the arm reaches the whole path', far < ARM.reach, `farthest ${far.toFixed(0)} of ${ARM.reach} mm`);

// 6. the operator screen shows one step at a time, with no gaps
check('steps follow each other', STEPS.every((s, i) => i === 0 || s[1] === STEPS[i - 1][2]) && STEPS[0][1] === 0, `${STEPS.length} steps`);

// 7. all parts are in the page
check('sensor board is complete', Object.keys(D.board).length === 80, `${Object.keys(D.board).length - 1} parts and the bare board`);
check('gripper has its key parts', ['cell_left', 'cell_right', 'board_cover', 'pad_left', 'pad_right', 'motor', 'rail'].every(n => D.bodies.some(b => b.id === n)), `${D.bodies.length} bodies`);
console.log(bad ? `${bad} check(s) failed` : 'all checks passed');
process.exit(bad ? 1 : 0);
