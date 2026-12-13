// Source-bound record regression, not an engine simulation.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const canonical = process.argv[2] || 'rules/matrix/ultraviolet-hosts.yml';
const auditPath = process.argv[3] || 'references/audits/matrix-independent-pdf050-uv-gm-discretion-2026-12-13.json';
const record = JSON.parse(readFileSync(canonical, 'utf8'));
const audit = JSON.parse(readFileSync(auditPath, 'utf8'));
assert.equal(record.data.publication.source_pdf_sha256,audit.source.sha256);
assert.equal(audit.bindings.length,2);
for (const b of audit.bindings) {
  const actual = b.pointer.split('/').slice(1).reduce((v,k)=>v[k],record);
  assert.equal(typeof actual,'string');
  assert.equal(actual,b.current_value,b.pointer);
}
const env = record.data.environment;
assert.match(env.system_operations,/\bmay\b/i);
assert.match(env.system_operations,/appropriately difficult/i);
assert.doesNotMatch(env.system_operations,/\d/);
assert.match(env.gm_discretion,/\bmay\b/i);
assert.match(env.gm_discretion,/metaphor/i);
assert.match(env.gm_discretion,/adventure/i);
assert.equal(audit.bindings[0].source_facts.optional,true);
assert.equal(audit.bindings[0].source_facts.fixed_rating_or_target_number,null);
assert.equal(audit.bindings[1].source_facts.decides_permitted_actions,true);
assert.equal(audit.bindings[1].source_facts.chooses_resolution_mechanics,true);
assert.equal(audit.bindings[1].source_facts.fixed_modifier,null);
console.log('17 source-bound record/reference assertions passed (not engine tests).');
