// node tests/run.js: runs the browser preview tests (sequencer, pitch range, VCA release).
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url)); let failed = 0;
for (const t of ['seq.test.js', 'range.test.js', 'release.test.js']) {
  console.log(`\n== ${t}`); const r = spawnSync(process.execPath, [path.join(here, t)], { stdio: 'inherit' }); if (r.status !== 0) failed++;
}
console.log(failed ? `\n${failed} test file(s) failed` : '\nall preview tests passed'); process.exit(failed ? 1 : 0);
