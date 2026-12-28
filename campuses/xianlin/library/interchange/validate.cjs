// Use the official Khronos validator module from the caller's tool cache.
// The sidecar is bound to the exact input bytes, not just to a name or count.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const validator = require('gltf-validator');

async function check(asset, out) {
  if (!asset || !out || process.argv.length !== 4) {
    throw Error('Usage: node validate.cjs input.glb report.json');
  }
  const glb = fs.readFileSync(asset);
  const sha256 = createHash('sha256').update(glb).digest('hex');
  const report = await validator.validateBytes(glb, {
    uri: path.basename(asset), maxIssues: 10000
  });
  report.sha256 = sha256;
  fs.writeFileSync(out, JSON.stringify(report, null, 1) + '\n', {flag:'wx'});
  const {numErrors, numWarnings, numInfos, numHints, messages} = report.issues;
  const groups = {};
  for (const {code} of messages) groups[code] = (groups[code] || 0) + 1;
  console.log(JSON.stringify({sha256, numErrors, numWarnings, numInfos, numHints, groups}));
  if (numErrors || numWarnings || report.issues.truncated) process.exitCode = 1;
}
check(...process.argv.slice(2)).catch(e => {
  console.error(e); process.exitCode = 2;
});
