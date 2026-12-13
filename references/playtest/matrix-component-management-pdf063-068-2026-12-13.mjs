// FASA7909 PDF63–68 reference arithmetic only; no production resolver or source acceptance.
import assert from 'node:assert/strict';
const cases = [
 ['hardwire odd parts',Math.floor(101/2),50],
 ['hardwire time',3*2,6],
 ['upgrade odd design successes',Math.floor(5/2),2],
 ['salvage parts',1000/2,500],
 ['mismatch failure outcomes',Array.from({length:36},(_,i)=>[1+Math.floor(i/6),1+i%6]).filter(d=>d[0]===1&&d[1]===1).length,1],
 ['cranial memory',500/1000,.5],
 ['cranial hardening',4/10,.4],
 ['cranial MPCP',8/10,.8],
 ['cold ASIST rounds up',Math.ceil(7/2),4],
 ['icon rounds down',Math.floor(7/2),3],
 ['printed HW sum',[8,1,2,2,1,2,8,4,2].reduce((a,b)=>a+b),30],
 ['table HW sum',[8,1,2,2,1,4,8,4,2].reduce((a,b)=>a+b),32],
 ['SW sum',[8,6,6,6,6,8,4,8,8].reduce((a,b)=>a+b),60],
 ['printed hardware',30*8**2+1000,2920],
 ['printed software',60*8**2*110,422400],
 ['separate items',1000*7.5+1500*6+480*35+35+3+50+35*8+1000,34668],
 ['printed total',2920+422400+34668,459988],
 ['printed rounded discount example',Math.round(459988*.95),436989],
 ['shop reality HW',8*8**2,512],
 ['shop reality SW',8*8**2*110,56320],
 ['shop reality total',512+56320,56832],
 ['RI source variant difference',(32-30)*8**2,128]
];
for(const [id,actual,expected] of cases) assert.equal(actual,expected,id);
console.log(cases.length+' reference checks passed');
