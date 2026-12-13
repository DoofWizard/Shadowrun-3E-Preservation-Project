// FASA7909 Matrix SR3 original PDF137–144: independent reference checks.
// These assertions test original tabletop arithmetic, not production-engine behavior.
import assert from 'node:assert/strict';
const cases = [
 ['mental average rounded up', Math.ceil((6+5+5)/3), 6],
 ['masking', Math.ceil((5+4)/2), 5],
 ['hardening', Math.ceil(5/2), 3],
 ['IO speed', 6*100, 600],
 ['Hacking Pool', Math.floor((6+5)/3), 3],
 ['Detection Factor', Math.floor((5+4)/2)+1, 5],
 ['free forms allocation', 6*50+2*50, 400],
 ['form size', (4+1)**2*3, 75],
 ['form learning TN', 4+2-Math.floor(5/2), 4],
 ['form training days', 75/3, 25],
 ['improvised attack rating', 3*2, 6],
 ['improvised defense TN', Math.ceil(5/2), 3],
 ['sprite persona points', 3*3, 9],
 ['sprite frame points', 3*4, 12],
 ['sprite Pilot cost', 2*2, 4],
 ['sprite extra initiative dice cost', 2*3, 6],
 ['sprite loading rounded mean', Math.ceil((2+3)/2), 3],
 ['sprite loading base days', 2*3**2, 18],
 ['founder Karma with extra die', 2*3+3, 9],
 ['founding TN', 12+2-2-2, 10],
 ['tribe membership 3D6+1 maximum', 3*6+1, 19],
 ['tribe membership 4D6 maximum', 4*6, 24],
 ['third submersion grade', 2*3+10, 16]
];
for (const [id, result, expected] of cases) assert.equal(result, expected, id);
// Keep both printed resource rows for 4 and 5; no archival precedence.
const table = [[2,5,'Squatter'],[4,7,'Low'],[8,9,'Middle'],[10,11,'High'],[12,12,'Luxury']];
const applicable = roll => table.filter(([lo,hi])=>lo<=roll&&roll<=hi).map(row=>row[2]);
assert.deepEqual(applicable(4),['Squatter','Low']);
assert.deepEqual(applicable(5),['Squatter','Low']);
console.log(cases.length+2+' original-reference assertions passed');
