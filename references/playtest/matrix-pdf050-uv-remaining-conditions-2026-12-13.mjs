// Reference checks only; run from repo root with Node.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const r=JSON.parse(readFileSync('rules/matrix/ultraviolet-hosts.yml','utf8'));
const expected=[
  [
    "/data/environment/reaction",
    "Calculated normally; standard Response Increase and pure DNI Reaction and Initiative bonuses apply; reality-filter bonus does not."
  ],
  [
    "/data/environment/damage",
    "Physical and Stun damage applies to the character's actual body, not persona or cyberterminal."
  ],
  [
    "/data/environment/skills/normal",
    true
  ],
  [
    "/data/environment/skills/magical",
    false
  ],
  [
    "/data/environment/skills/missing_skill_substitution",
    "Half Computer (Programming), rounded down."
  ],
  [
    "/data/environment/skills/plugged_in_skillsoft",
    true
  ],
  [
    "/data/environment/skills/hacking_pool_with_skillsoft",
    "Only with DIMAP option (Cannon Companion p61)."
  ],
  [
    "/data/environment/utilities/active_memory",
    "Manifest as physical tools appropriate to host metaphor."
  ],
  [
    "/data/environment/utilities/weapon_like_tools",
    "Normal game statistics and corresponding skills."
  ],
  [
    "/data/environment/utilities/gm_options",
    "May grant a skill equal to utility rating, a target number modifier, extra dice or complementary dice."
  ],
  [
    "/data/environment/subjective_time",
    "GM chooses elapsed time."
  ]
];
let n=0;
for(const [p,e] of expected){assert.deepEqual(p.split('/').slice(1).reduce((v,k)=>v[k],r),e,p);n++;}
for(const [x,y] of [[0,0],[1,0],[2,1],[3,1],[5,2],[6,3],[7,3],[8,4]]){assert.equal(Math.floor(x/2),y);n++;}
for(const [plugged,dimap,allowed] of [[true,false,false],[true,true,true],[false,false,false],[false,true,false]]){assert.equal(plugged&&dimap,allowed);n++;}
console.log(n+' reference assertions passed; not an engine test');
