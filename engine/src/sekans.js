// sekans.js — keyframes for a story through Theatre.js (@theatre/core, bundled to /engine/vendor/theatre-core.js).
// A story writes its keyframes as plain lists:  KEYS = { baba: { look: [[0, .4], [2.5, -.6, 'io']], expr: [[0, 'neutral'], [3, 'surprised']] } }
// and this file turns them into a Theatre project state. Rendering seeks the sequence frame by frame
// (sheet.sequence.position = t), so every frame is exact. The same state can be opened in @theatre/studio to edit by hand.
// ease of the segment that STARTS at a keyframe: 'io' (default, ease in-out), 'lin', 'in', 'out', 'hold' (jump at the next key)
import { getProject, types } from '/engine/vendor/theatre-core.js';
const HANDLES = { io: [.5, 0], lin: [.33, .33], in: [.6, 0], out: [.2, .6] };      // [outX, outY] of this key
const INH = { io: [.5, 1], lin: [.67, .67], in: [.8, .9], out: [.4, 1] };            // [inX, inY] of the next key
export function stateFrom(sheet, keys, length) {
  const byObj = {}; let n = 0;
  for (const [obj, props] of Object.entries(keys)) {
    const trackData = {}, trackIdByPropPath = {};
    for (const [prop, list] of Object.entries(props)) {
      const id = `t${n++}`; trackIdByPropPath[JSON.stringify([prop])] = id;
      const kfs = list.map(([t, v, e], i) => {
        const prev = i ? (list[i - 1][2] || 'io') : 'io', ease = e || 'io';
        return { id: `${id}k${i}`, position: t, value: v, type: 'bezier', connectedRight: ease !== 'hold' && typeof v !== 'string',
          handles: [...(INH[prev] || INH.io), ...(HANDLES[ease] || HANDLES.io)] };
      });
      trackData[id] = { type: 'BasicKeyframedTrack', __debugName: `${obj}:${prop}`, keyframes: kfs };
    }
    byObj[obj] = { trackData, trackIdByPropPath };
  }
  return { sheetsById: { [sheet]: { staticOverrides: { byObject: {} }, sequence: { subUnitsPerUnit: 30, length, type: 'PositionalSequence', tracksByObject: byObj } } },
    definitionVersion: '0.4.0', revisionHistory: [] };
}
// objects: { name: { prop: default } }  (a string default becomes a stringLiteral prop whose options are every value used)
export async function sekans(name, objects, keys, length) {
  const project = getProject(name.padEnd(3, '_').slice(0, 32), { state: stateFrom('Sahne', keys, length) });
  const sheet = project.sheet('Sahne'), O = {};
  for (const [obj, defs] of Object.entries(objects)) {
    const conf = {};
    for (const [k, v] of Object.entries(defs)) {
      if (typeof v === 'string') { const opts = new Set([v, ...((keys[obj] || {})[k] || []).map(x => x[1])]); conf[k] = types.stringLiteral(v, Object.fromEntries([...opts].map(o => [o, o]))); }
      else conf[k] = v;
    }
    O[obj] = sheet.object(obj, conf);
  }
  await project.ready;
  return t => { sheet.sequence.position = Math.min(t, length); const v = {}; for (const k in O) v[k] = O[k].value; return v; };
}
