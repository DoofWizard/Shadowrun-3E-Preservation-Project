import assert from 'node:assert/strict';
// FASA7909, printed pp54–58 / PDF55–59. Independent reference cases only.
// No production implementation, no adjudication of printed OMC price or design-time unit.
const effectiveHours = h => Math.min(h, 8) + Math.max(0, Math.min(h, 15)-8)*0.5 + Math.max(0,h-15)*0.25;
const cases = [
 ['ordinary workday',effectiveHours(8),8],
 ['printed overtime example',effectiveHours(10),9],
 ['post-15-hour boundary',effectiveHours(16),11.75],
 ['shift example',[5,8,7].reduce((a,b)=>a+b),20],
 ['moderate wound',2*0.5,1],
 ['failed task discovery',Math.ceil(17/6),3],
 ['odd MPCP design TN',Math.floor(7/2),3],
 ['encoder dice cap',Math.min(8,5),5],
 ['active memory installation',Math.ceil(201/200),2],
 ['hot ASIST parts M4',25*4**2+1250,1650],
 ['cold ASIST parts M4',25*4+1250,1350],
 ['hardening parts H3',35*3**2,315],
 ['hardening days M4 H3',4*3,12],
 ['ICCM parts M4',35*4+1000,1140],
 ['ICCM days M4',2*4,8],
 ['icon parts I3',35*3**2,315],
 ['I/O speed days 110',Math.ceil(110/100),2],
 ['I/O speed parts 110',35*Math.ceil(110/10),385],
 ['maximum I/O M4',100*4,400],
 ['maser installation M4',4+4,8],
 ['MPCP parts M4',35*4**2,560],
 ['combined persona cap M4',3*4,12]
];
for (const [name,actual,expected] of cases) assert.equal(actual,expected,name);
console.log(`${cases.length}/${cases.length} construction reference cases passed`);
