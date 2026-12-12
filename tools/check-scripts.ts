import { compileScript } from '../src/engine/script';
import fs from 'node:fs';
const d = JSON.parse(fs.readFileSync('public/content/content.json', 'utf8'));
for (const ep of d.episodes) {
  const r = compileScript(ep.script, { characters: d.characters, assets: d.assets, startOutfit: ep.startOutfit, investigations: ep.investigations });
  console.log(ep.number, ep.title, ep.status, 'steps', r.steps.length, 'diag', r.diagnostics.length);
  for (const x of r.diagnostics.slice(0, 15)) console.log('   ', x.line + 1, x.level, x.msg);
  for (const inv of ep.investigations ?? []) {
    const at = r.steps.find((s) => s.invest === inv.id);
    console.log('  조사', inv.name, inv.hotspots.length, 'used', !!at);
    for (const h of inv.hotspots) {
      const rr = compileScript(h.script, { characters: d.characters, assets: d.assets, startOutfit: ep.startOutfit, from: at });
      if (rr.diagnostics.length) console.log('     ', h.label, rr.diagnostics.map((x) => `${x.line + 1}:${x.msg}`).join(' | '));
    }
  }
}
