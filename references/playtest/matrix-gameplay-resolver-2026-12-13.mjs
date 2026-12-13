// Standalone Matrix gameplay candidate fixture, not production runtime integration.
export const profile = {
  "kind": "sr3_gameplay_resolution_candidate",
  "status": "implemented_review_candidate_not_source_erratum",
  "activation": "explicit_gameplay_candidate_only",
  "source": {
    "catalog": "FASA7909",
    "original_sha256": "b5be5f7d6b51823ea51545b7816f3813ddc9f3bf4b674e4aa261030edbdb02fe",
    "pinned_main": "b1c740a12a2c4fa47b5dd656b95f8b6c81fb4ecd"
  },
  "authority": "Owner requested implementation of remaining provisional gameplay rulings; individual choices made by implementer for review, not verbatim owner votes or publisher rulings. Existing production gate and exclusive publication authority unchanged.",
  "strict_archival": "Never apply this profile to archival exports or source-acceptance validation.",
  "prior_decisions": [
    {
      "path": "docs/ingestion/matrix-p47-playtest-override-2026-12-03.json",
      "blob": "bbcf9a13e4bca743264c8e0f9c6735fca0d625ff",
      "disposition": "retain all 5 prior owner defaults"
    },
    {
      "path": "docs/ingestion/matrix-p116-playtest-override-2026-12-03.json",
      "blob": "4aece8b9171cf1e5baafc5d9cf70a470d5751ded",
      "disposition": "retain 2D6 and 4/5/6/7 (last interim fallback). The earlier assistant candidate commit f8962a51c3522bf249cf741ad7c5bebe120ad34d misread owner reply as the three missing cells; do not consume that candidate."
    },
    {
      "path": "docs/ingestion/matrix-orange-trigger-step-project-override.json",
      "blob": "a7f6fdee74dd21e00c0ba046a0177a8ad89588be",
      "disposition": "retain +2 every generated Orange step"
    },
    {
      "path": "indexes/ingestion-ledger.md",
      "disposition": "p50 Blue roll 4 remains unassigned; use GM-designed branch, no inferred random result"
    }
  ],
  "decisions": {
    "omc_price": {
      "printed_pages": [
        54,
        168
      ],
      "physical_pdf_pages": [
        55,
        169
      ],
      "source_record": {
        "path": "equipment/matrix/matrix-appendix-encoder-market-variants-p168.yml",
        "blob": "a2542397f4f9a6e467e81ee0f9e5b0f908894c07",
        "pointer": "/data"
      },
      "choice": {
        "nuyen_per_mp": 5
      },
      "rationale": "5 agrees between chapter prose and appendix; chapter table 0.5 remains archived."
    },
    "quantum_availability": {
      "printed_pages": [
        54,
        168
      ],
      "physical_pdf_pages": [
        55,
        169
      ],
      "source_record": {
        "path": "equipment/matrix/matrix-appendix-encoder-market-variants-p168.yml",
        "blob": "a2542397f4f9a6e467e81ee0f9e5b0f908894c07",
        "pointer": "/data"
      },
      "choice": {
        "tn": 8,
        "time_unit": "month",
        "time": 1
      },
      "rationale": "Use later same-book reference-table figure for play, not a claimed erratum."
    },
    "response_hardware_multiplier": {
      "printed_pages": [
        66,
        67
      ],
      "physical_pdf_pages": [
        67,
        68
      ],
      "source_record": {
        "path": "rules/matrix/custom-terminal-pricing-p66-67.yml",
        "blob": "2a6638b69de26aee84811451dac0269122dea886",
        "pointer": "/data/hardware_multipliers/Response Increase"
      },
      "choice": {
        "factor": 2
      },
      "rationale": "Apply explicit general pricing formula to rating, preserve worked example as printed."
    },
    "erosion_targets": {
      "printed_pages": [
        73,
        164
      ],
      "physical_pdf_pages": [
        74,
        165
      ],
      "source_record": {
        "path": "rules/matrix/matrix-appendix-erosion-target-variant-p164.yml",
        "blob": "0bb9f8505f85d056df97b7fc507f742fa5966636",
        "pointer": "/data"
      },
      "choice": {
        "targets": [
          "Frames",
          "Personas",
          "SKs"
        ]
      },
      "rationale": "Use detailed chapter list by default; an explicit AI-specific rule can govern a narrower scope. No global AI immunity inferred."
    },
    "program_planning": {
      "printed_pages": [
        79,
        165
      ],
      "physical_pdf_pages": [
        80,
        166
      ],
      "source_record": {
        "path": "rules/matrix/matrix-appendix-program-planning-variant-p165.yml",
        "blob": "91fca188998f60f172a32597e91b182a51cba25b",
        "pointer": "/data"
      },
      "choice": {
        "base_tn": 4,
        "rating_1_to_4": -1,
        "rating_5_to_9": 0,
        "rating_10_plus": 1,
        "per_option": 1
      },
      "rationale": "Use the detailed chapter table, not its inconsistent printed example. Retain example and appendix separately."
    },
    "crashworm_effect": {
      "printed_pages": [
        93,
        167
      ],
      "physical_pdf_pages": [
        94,
        168
      ],
      "source_record": {
        "path": "rules/matrix/matrix-appendix-crashworm-effect-variant-p167.yml",
        "blob": "aa6a7997d4f0881cd158c6d8ffdb643ccf92851a",
        "pointer": "/data"
      },
      "choice": {
        "success": "roll_glitch_table",
        "automatic_crash": false
      },
      "rationale": "Use full chapter resolution rather than abbreviated result."
    },
    "crash_application_action": {
      "printed_pages": [
        96,
        162
      ],
      "physical_pdf_pages": [
        97,
        163
      ],
      "source_record": {
        "path": "rules/matrix/matrix-appendix-system-operation-action-variant-p162.yml",
        "blob": "f110668667b1e63cbe41157450a60604ead5318c",
        "pointer": "/data"
      },
      "choice": {
        "action": "Simple"
      },
      "rationale": "Use explicit operation entry in chapter; preserve appendix Complex."
    },
    "trace_hunt": {
      "printed_pages": [
        104,
        106,
        166
      ],
      "physical_pdf_pages": [
        105,
        107,
        167
      ],
      "source_record": {
        "path": "rules/matrix/matrix-appendix-trace-hunt-test-variant-p166.yml",
        "blob": "94190d3f728f97bf645abf6f20fea3edaa0e44d2",
        "pointer": "/data"
      },
      "choice": {
        "attack_dice": "system_security_value",
        "defense_dice": "evasion",
        "defense_tn": "trace_ic_rating",
        "redirect_tn_per_successful_operation": 1,
        "success_requires_net": 1
      },
      "rationale": "Use detailed opposed chapter resolution; normal core combat TN still applies."
    },
    "cerebropathic_tn": {
      "printed_pages": [
        107,
        166
      ],
      "physical_pdf_pages": [
        108,
        167
      ],
      "source_record": {
        "path": "rules/matrix/matrix-appendix-cerebropathic-test-variant-p166.yml",
        "blob": "258b7872dd4e215104f304c27ae3f18d35fa3435",
        "pointer": "/data"
      },
      "choice": {
        "tn": "max(willpower,intelligence)",
        "dice_factor": 2
      },
      "rationale": "Use specific chapter stress rule including its ICCM and cold ASIST exceptions."
    },
    "suspend_icon_io": {
      "printed_pages": [
        123
      ],
      "physical_pdf_pages": [
        124
      ],
      "source_record": {
        "path": "rules/matrix/matrix-improvised-combat-persona-modes-p122-123.yml",
        "blob": "0f46ea9d26f34aed6bde8421a438323e1fb945c2",
        "pointer": "/data/suspension"
      },
      "choice": {
        "baseline": "pre_suspension_mpcp",
        "factor": 25
      },
      "rationale": "Explicit project interpretation: capture MPCP immediately before suspension; do not use temporary 1 or recalculate on repeated activation."
    },
    "tribal_resources": {
      "printed_pages": [
        143
      ],
      "physical_pdf_pages": [
        144
      ],
      "source_record": {
        "path": "rules/matrix/matrix-otaku-tribes-p142-143.yml",
        "blob": "634776d8b78d04fe0cba0b82dcae83bb2f003664",
        "pointer": "/data/generation/resources"
      },
      "choice": {
        "ranges": [
          [
            2,
            3,
            "Squatter"
          ],
          [
            4,
            7,
            "Low"
          ],
          [
            8,
            9,
            "Middle"
          ],
          [
            10,
            11,
            "High"
          ],
          [
            12,
            12,
            "Luxury"
          ]
        ]
      },
      "rationale": "Resolve overlapping 4–5 in favor of Low for play; preserve original overlapping table."
    },
    "switch_baseline": {
      "printed_pages": [
        146
      ],
      "physical_pdf_pages": [
        147
      ],
      "source_record": {
        "path": "rules/matrix/matrix-otaku-submersion-echoes-fading-p143-146.yml",
        "blob": "c2aad0527960a659fa796b9ebad0598eeb62ee9e",
        "pointer": "/data/static/switch/increase_cap"
      },
      "choice": {
        "baseline": "persistent_unmodified_persona_rating",
        "cap_factor": 1.5,
        "rounding": "floor",
        "max_increased_attributes": 2,
        "conserve_total": true
      },
      "rationale": "Use current permanent rating including earned permanent improvements but exclude temporary reallocations; absolute ceiling, no recursive stacking."
    },
    "sk_utility_pool": {
      "printed_pages": [
        148
      ],
      "physical_pdf_pages": [
        149
      ],
      "source_record": {
        "path": "rules/matrix/matrix-sk-design-p147-148.yml",
        "blob": "8e724ad31ee9e2505b1c92f32e9d3fc92bb3bf38",
        "pointer": "/data/frame_points/utility_pool"
      },
      "choice": {
        "min": 0,
        "max": "MPCP",
        "cost_per_point": 2
      },
      "rationale": "Optional purchase and zero pool permitted; refresh and allocation rules still apply to purchased points."
    },
    "locate_slave_utility": {
      "printed_pages": [
        162,
        163
      ],
      "physical_pdf_pages": [
        163,
        164
      ],
      "source_record": {
        "path": "rules/matrix/matrix-appendix-operation-reference-qualifications-p162-163.yml",
        "blob": "c7bc6859d6a8d071f0f4c5ae25047216f2f97d90",
        "pointer": "/data/locate_slave"
      },
      "choice": {
        "utility": "Browse"
      },
      "rationale": "Matrix agrees in both tables; core p217 Analyze remains an archived variant."
    },
    "probe_resolution": {
      "printed_pages": [
        166
      ],
      "physical_pdf_pages": [
        167
      ],
      "source_record": {
        "path": "rules/matrix/matrix-appendix-ic-reference-variants-p166.yml",
        "blob": "ab123e488f9509bc581f673a233aa461234d88df",
        "pointer": "/data/probe"
      },
      "choice": {
        "test": "separate_probe_rating_test",
        "dice": "IC_rating",
        "tn": "detection_factor",
        "successes": "add_to_security_tally"
      },
      "rationale": "Retain detailed accepted core resolution; do not double-count by also adding bonus security dice."
    },
    "sparky_damage_track": {
      "printed_pages": [
        166
      ],
      "physical_pdf_pages": [
        167
      ],
      "source_record": {
        "path": "rules/matrix/matrix-appendix-ic-reference-variants-p166.yml",
        "blob": "ab123e488f9509bc581f673a233aa461234d88df",
        "pointer": "/data/sparky"
      },
      "choice": {
        "character_damage_track": "Stun"
      },
      "rationale": "Preserve core damage track plus Matrix ICCM resistance extension."
    },
    "custom_wireless_prices": {
      "printed_pages": [
        67,
        170
      ],
      "physical_pdf_pages": [
        68,
        171
      ],
      "source_record": {
        "path": "rules/matrix/matrix-appendix-wireless-price-variants-p170.yml",
        "blob": "92ad8fb3d3055ab7e107b262bc88c34efa46b933",
        "pointer": "/data"
      },
      "choice": {
        "parts": 560,
        "devices": {
          "Laser": 2500,
          "Microwave": 5000
        }
      },
      "rationale": "Use appendix formula; listed device values reproduce chapter totals. Additional separately required equipment remains governed by existing component rules."
    }
  }
};
export function resolveMatrixCandidate(profile, key, params, options) {
  if (options?.mode !== "gameplay_candidate") throw new Error("Explicit candidate gameplay mode required; archival mode forbidden");
  if (!Object.prototype.hasOwnProperty.call(profile.decisions,key)) throw new Error("Unknown decision");
  const entry=profile.decisions[key], c=entry.choice;
  if (options?.liveBlobs?.[entry.source_record.path] !== entry.source_record.blob) throw new Error("Baseline missing or changed; targeted review required");
  const int=(n,min,max=Number.MAX_SAFE_INTEGER)=>{if(!Number.isSafeInteger(n)||n<min||n>max)throw new Error("Invalid game rating");return n};
  switch(key){
    case "omc_price": return c.nuyen_per_mp*int(params.mp,0);
    case "quantum_availability": return {...c};
    case "response_hardware_multiplier": return c.factor*int(params.rating,0,3);
    case "erosion_targets": return c.targets.includes(params.type);
    case "program_planning": {const r=int(params.rating,1),n=int(params.options,0);return c.base_tn+(r<=4?c.rating_1_to_4:r<=9?c.rating_5_to_9:c.rating_10_plus)+c.per_option*n;}
    case "crashworm_effect": return {...c};
    case "crash_application_action": return c.action;
    case "trace_hunt": return {attack_dice:int(params.securityValue,1),attack_tn_modifier:int(params.redirects,0)*c.redirect_tn_per_successful_operation,defense_dice:int(params.evasion,0),defense_tn:int(params.icRating,1),starts_location_cycle:int(params.attackSuccesses,0)-int(params.defenseSuccesses,0)>=c.success_requires_net};
    case "cerebropathic_tn":return {dice:c.dice_factor*int(params.icRating,1),tn:Math.max(int(params.willpower,1),int(params.intelligence,1))};
    case "suspend_icon_io":return int(params.preSuspensionMpcp,1)*c.factor;
    case "tribal_resources":{const r=int(params.roll,2,12);return c.ranges.find(x=>r>=x[0]&&r<=x[1])[2];}
    case "switch_baseline":return {absolute_cap:Math.floor(int(params.persistentRating,1)*c.cap_factor),max_increased_attributes:c.max_increased_attributes,conserve_total:c.conserve_total};
    case "sk_utility_pool":return {rating:int(params.pool,c.min,int(params.mpcp,1)),point_cost:params.pool*c.cost_per_point};
    case "locate_slave_utility":return c.utility;
    case "probe_resolution":return {...c};
    case "sparky_damage_track":return c.character_damage_track;
    case "custom_wireless_prices":if(!Object.prototype.hasOwnProperty.call(c.devices,params.type))throw new Error("No candidate price for this device");return c.parts+c.devices[params.type];
    default:throw new Error("Unhandled decision");
  }
}
export function runMatrixCandidateTests(profile){
 const liveBlobs=Object.fromEntries(Object.values(profile.decisions).map(x=>[x.source_record.path,x.source_record.blob]));
 const opt={mode:"gameplay_candidate",liveBlobs},cases=[];
 const eq=(id,key,params,expected)=>{const actual=resolveMatrixCandidate(profile,key,params,opt);if(JSON.stringify(actual)!==JSON.stringify(expected))throw new Error(id+" "+JSON.stringify(actual));cases.push(id)};
 const reject=(id,fn)=>{try{fn()}catch(e){cases.push(id);return}throw new Error("Expected rejection: "+id)};
 eq("omc10","omc_price",{mp:10},50);
 eq("encoder","quantum_availability",{},{tn:8,time_unit:"month",time:1});
 eq("RI1","response_hardware_multiplier",{rating:1},2);eq("RI2","response_hardware_multiplier",{rating:2},4);eq("RI3","response_hardware_multiplier",{rating:3},6);
 for(const t of ["Frames","Personas","SKs"])eq("erosion-"+t,"erosion_targets",{type:t},true);
 eq("erosion-AI","erosion_targets",{type:"AIs"},false);
 for(const [rating,expected] of [[1,3],[4,3],[5,4],[9,4],[10,5]])eq("plan-"+rating,"program_planning",{rating,options:0},expected);
 eq("plan-example-rating6-one-option","program_planning",{rating:6,options:1},5);
 eq("glitch","crashworm_effect",{},{success:"roll_glitch_table",automatic_crash:false});
 eq("simple","crash_application_action",{},"Simple");
 const trace={securityValue:6,redirects:2,evasion:6,icRating:8,attackSuccesses:4,defenseSuccesses:1};
 eq("trace","trace_hunt",trace,{attack_dice:6,attack_tn_modifier:2,defense_dice:6,defense_tn:8,starts_location_cycle:true});
 eq("trace-tie","trace_hunt",{...trace,defenseSuccesses:4},{attack_dice:6,attack_tn_modifier:2,defense_dice:6,defense_tn:8,starts_location_cycle:false});
 eq("stress","cerebropathic_tn",{icRating:6,willpower:5,intelligence:7},{dice:12,tn:7});
 eq("suspend","suspend_icon_io",{preSuspensionMpcp:8},200);
 for(let r=2;r<=12;r++)eq("tribe-"+r,"tribal_resources",{roll:r},r<=3?"Squatter":r<=7?"Low":r<=9?"Middle":r<=11?"High":"Luxury");
 eq("switch5","switch_baseline",{persistentRating:5},{absolute_cap:7,max_increased_attributes:2,conserve_total:true});
 eq("switch6","switch_baseline",{persistentRating:6},{absolute_cap:9,max_increased_attributes:2,conserve_total:true});
 eq("sk-zero","sk_utility_pool",{pool:0,mpcp:12},{rating:0,point_cost:0});
 eq("sk-max","sk_utility_pool",{pool:12,mpcp:12},{rating:12,point_cost:24});
 eq("slave","locate_slave_utility",{},"Browse");
 eq("probe","probe_resolution",{},{test:"separate_probe_rating_test",dice:"IC_rating",tn:"detection_factor",successes:"add_to_security_tally"});
 eq("sparky","sparky_damage_track",{},"Stun");
 eq("laser","custom_wireless_prices",{type:"Laser"},3060);eq("microwave","custom_wireless_prices",{type:"Microwave"},5560);
 reject("archival-rejected",()=>resolveMatrixCandidate(profile,"omc_price",{mp:10},{...opt,mode:"strict_archival"}));
 reject("stale-baseline-rejected",()=>resolveMatrixCandidate(profile,"omc_price",{mp:10},{...opt,liveBlobs:{}}));
 reject("unknown-rule",()=>resolveMatrixCandidate(profile,"unknown",{},opt));
 reject("pool-over-cap",()=>resolveMatrixCandidate(profile,"sk_utility_pool",{pool:13,mpcp:12},opt));
 reject("tribe-invalid",()=>resolveMatrixCandidate(profile,"tribal_resources",{roll:13},opt));
 return {passed:cases.length,failed:0,cases};
}
