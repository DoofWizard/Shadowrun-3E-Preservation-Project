"""Candidate read-only adapter for seven observed FanPro10653 original receipts.

Use only AFTER existing authenticated archive, Git transition, confirmation and
custody checks. No original-source review or formal acceptance is asserted.
The old adapter remains authoritative for other formats.
"""
import hashlib
import json
import re

MANIFEST = 'sources/manifests/TargetWastelands.yml'
SOURCE = 'source.fanpro-10653'
SOURCE_SHA = '31db497dcbe649eda35b596ed2dff9475241518027137c65f35ea720b03d0c6b'
SCOPES = {
 'rules/hazards/target-wastelands-navigation-test.yml': ('rule.hazards.target-wastelands-navigation-test','108','109','rule_procedure','navigation'),
 'rules/hazards/target-wastelands-survival-test.yml': ('rule.hazards.target-wastelands-survival-test','105-108','106-109','rule_procedure','survival'),
 'entities/gear/target-wastelands-underwater-systems.yml': ('catalog.gear.target-wastelands-underwater-systems','130-132','131-133','equipment_stat','nested'),
 'rules/hazards/target-wastelands-deep-sea-game-information.yml': ('rule.hazards.target-wastelands-deep-sea-game-information','130-131','131-132','rule_procedure','nested'),
 'rules/equipment/target-wastelands-desert-equipment-stress.yml': ('rule.equipment.target-wastelands-desert-equipment-stress','116-117','117-118','rule_procedure','registration'),
 'entities/gear/target-wastelands-biohazard-equipment.yml': ('catalog.gear.target-wastelands-biohazard-equipment','112-113','113-114','equipment_stat','registration'),
 'rules/critters/target-wastelands-toxic-critters-domains.yml': ('rule.critters.target-wastelands-toxic-critters-domains','114-115','115-116','rule_procedure','registration'),
 'rules/critters/target-wastelands-mutation.yml': ('rule.critters.target-wastelands-mutation','113-114','114-115','rule_procedure','mutation'),
}
KEYS = {
 'navigation': set('exact_readback manifest_blob_sha manifest_commit_sha path previous_manifest_blob_sha record_id semantic_blob_sha semantic_commit_sha status'.split()),
 'survival': set('exact_readback manifest_blob_sha manifest_commit_sha path previous_manifest_blob_sha record_id semantic_blob_sha semantic_commit_sha status'.split()),
 'nested': set('blob_sha commit_sha exact_readback path prior_blob_sha prior_manifest_preserved record status'.split()),
 'registration': set('manifest_blob_sha manifest_commit_sha manifest_path prewrite_library_id prior_manifest_blob_sha registration status'.split()),
 'mutation': set('blob_sha commit_sha path prewrite_library_file_id prior_blob_sha record_id semantic_blob_sha semantic_commit_sha status'.split()),
}
def need(ok, reason):
    if not ok: raise ValueError(reason)
def digest(raw): return hashlib.sha256(raw).hexdigest()
def blob(raw): return hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
def pairs(items):
    out={}
    for k,v in items:
        need(k not in out,'duplicate_receipt_key'); out[k]=v
    return out

def exact(a,b):
    return json.dumps(a,sort_keys=True,separators=(',',':'),ensure_ascii=False)==json.dumps(b,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def hexpin(x,n): return isinstance(x,str) and re.fullmatch(r'[0-9a-f]{'+str(n)+r'}',x) is not None

def verify_candidate(receipt_raw,snapshot_raw,semantic_raw,confirm,*,manifest_path,index_commit,index_blob,parent_blob,semantic_commit,semantic_blob,index_pointer,parse):
    """Lower-level compatibility only; caller must independently prove Git transition and custody."""
    need(manifest_path==MANIFEST,'manifest_path')
    need(all(hexpin(x,40) for x in (index_commit,index_blob,parent_blob,semantic_commit,semantic_blob)),'external_pins')
    need(blob(snapshot_raw)==index_blob and blob(semantic_raw)==semantic_blob,'actual_bytes_pin')
    r=json.loads(receipt_raw,object_pairs_hook=pairs)
    need(isinstance(r,dict) and isinstance(confirm,dict),'receipt_objects')
    p=confirm.get('path'); need(p in SCOPES,'record_scope')
    rid,pr,pdf,cls,kind=SCOPES[p]
    need(set(r)==KEYS[kind],'receipt_fields')
    expected={'protocol':'sr3-gate/v1','status':'verified','source':SOURCE,'pdf_sha256':SOURCE_SHA,'path':p,'record_id':rid,'printed_pages':pr,'pdf_pages':pdf,'commit_sha':semantic_commit,'expected_blob_sha':semantic_blob,'readback_blob_sha':semantic_blob,'candidate_sha256':digest(semantic_raw)}
    need(all(k in confirm and exact(confirm[k],v) for k,v in expected.items()) and hexpin(confirm.get('immutable_sha256'),64),'confirm_identity')
    rec=parse(semantic_raw); m=parse(snapshot_raw)
    need(isinstance(rec,dict) and all(exact(rec.get(k),v) for k,v in {'id':rid,'source':SOURCE,'printed_pages':pr,'pdf_pages':pdf,'edition_scope':'SR3','content_class':[cls]}.items()),'semantic_scope')
    need(isinstance(m,dict) and all(exact(m.get(k),v) for k,v in {'id':SOURCE,'catalog_number':'FanPro10653','edition':'SR3','publisher':'FanPro','source_pdf_sha256':SOURCE_SHA}.items()),'manifest_identity')
    need(isinstance(index_pointer,str) and re.fullmatch(r'/verified_semantic_records/(0|[1-9][0-9]*)',index_pointer),'pointer')
    regs=m.get('verified_semantic_records'); i=int(index_pointer.rsplit('/',1)[1]); need(isinstance(regs,list) and i<len(regs),'registration_pointer')
    entry={'id':rid,'path':p,'printed_pages':pr,'pdf_pages':pdf,'content_class':cls,'commit_sha':semantic_commit,'blob_sha':semantic_blob,'candidate_sha256':confirm['candidate_sha256'],'immutable_sha256':confirm['immutable_sha256'],'gate_status':'verified'}
    need(exact(regs[i],entry),'registration_fields')
    need(sum(isinstance(x,dict) and x.get('id')==rid and x.get('path')==p and x.get('commit_sha')==semantic_commit and x.get('blob_sha')==semantic_blob for x in regs)==1,'registration_duplicate')
    if kind in ('survival', 'navigation'):
        pins=(r['manifest_commit_sha'],r['manifest_blob_sha'],r['previous_manifest_blob_sha'])
        need(r['exact_readback'] is True and r['status']=='indexed','readback_status')
        need((r['path'],r['record_id'],r['semantic_commit_sha'],r['semantic_blob_sha'])==(p,rid,semantic_commit,semantic_blob),'receipt_semantic')
    elif kind=='nested':
        pins=(r['commit_sha'],r['blob_sha'],r['prior_blob_sha'])
        need(r['path']==MANIFEST and r['exact_readback'] is True and r['prior_manifest_preserved'] is True and r['status']=='indexed','readback_status')
        need(exact(r['record'],entry),'receipt_nested_record')
    elif kind=='registration':
        pins=(r['manifest_commit_sha'],r['manifest_blob_sha'],r['prior_manifest_blob_sha'])
        need(r['manifest_path']==MANIFEST and r['status']=='verified','readback_status')
        need(exact(r['registration'],entry),'receipt_registration')
        need(isinstance(r['prewrite_library_id'],str) and re.fullmatch(r'libfile_[0-9a-f]+',r['prewrite_library_id']),'prewrite_locator')
    else:
        pins=(r['commit_sha'],r['blob_sha'],r['prior_blob_sha'])
        need(r['path']==MANIFEST and r['status']=='exact_readback_individual_registration_verified','readback_status')
        need((r['record_id'],r['semantic_commit_sha'],r['semantic_blob_sha'])==(rid,semantic_commit,semantic_blob),'receipt_semantic')
        need(isinstance(r['prewrite_library_file_id'],str) and re.fullmatch(r'libfile_[0-9a-f]+',r['prewrite_library_file_id']),'prewrite_locator')
    need(pins==(index_commit,index_blob,parent_blob),'receipt_pins')
    return {'status':'candidate_original_receipt_compatibility','schema':'tw-legacy-'+kind+'/v1','index_commit':index_commit,'index_blob':index_blob,'receipt_sha256':digest(receipt_raw),'snapshot_sha256':digest(snapshot_raw),'formal_acceptance':False,'independent_custody_attested_by_adapter':False,'explicit_readback_boolean':kind in ('survival','navigation','nested')}

# Exact historical transactions observed in the original archives.
HISTORICAL = {'rules/hazards/target-wastelands-survival-test.yml': ('3853e0ff0b26f5ba2afc64541486cf0c926242e4', '552fbfffede7da1e79a21087a3440a5100eac393'), 'entities/gear/target-wastelands-underwater-systems.yml': ('6e8bfe06e97190c7721cd020326cc5f8a4b9ce65', '64cf5a5fb2689a5845a6236f99d4256f418b174c'), 'rules/hazards/target-wastelands-deep-sea-game-information.yml': ('f96650069eda551e48b2b3e170a1aa0628916dd0', 'f48e92ec56c7d2ffd44ee70b32c7504228732679'), 'rules/equipment/target-wastelands-desert-equipment-stress.yml': ('41594badee9470ff36b6109f9051ffc86acd7d2e', '848ea4b63e312b1fe5d11650639222efab6ce2ba'), 'entities/gear/target-wastelands-biohazard-equipment.yml': ('5b14c86f5a9cbf2f689cda132754549227a458f4', '02577686eaab006454d26da06b7dc1fc394f8d73'), 'rules/critters/target-wastelands-toxic-critters-domains.yml': ('0391d85c27fe20fe83ba302664870979a23f7d83', 'd3358a87b50bb62def203febaab1ec9900822373'), 'rules/critters/target-wastelands-mutation.yml': ('85ef7b61046b2d26203b9e540f6ab2c6490cdec7', '30ee0558712c1e76f110a56be48eb85ea9286d03')}


# These archives use the same receipt fields, but have distinct, independently
# verified transaction identities. Do not admit a generic "latest" successor.
EXTRA = {
    ('rules/hazards/target-wastelands-navigation-test.yml',
     '5c04262fd92666bd5e887602fd3a6566039c2835'):
        ('f8d2d7372373c74be154cc122d98d4f4f4849635',
         '4cb6d7b2aaf3a6d4a0939c6b76115c676495e4f5',
         'c39611d60a2bbd3aedfa9b9e07269f5390f3b1e9',
         '23dd6cb710a9690ef4e0edc0e452d3453d1888df'),
    ('rules/hazards/target-wastelands-survival-test.yml',
     '0d7efdbdcc3e93e4abe177c4ab63820e654a5ccf'):
        ('5bebbc30be83899595481539bd09e7f460c74ec4',
         '224b2e1d893b7246d59b1056daf4b6072bcd2aa4',
         '9c570cfe8cc7d2d88dd99e1f431c2cecbd914ae2',
         'b34c7804b53e9d980a08e41cc68b4ced8dfd2d57'),
}


def applies(manifest_path, confirm):
    if (manifest_path != MANIFEST or not isinstance(confirm, dict) or
            not isinstance(confirm.get('path'), str) or
            not isinstance(confirm.get('commit_sha'), str)):
        return False
    path, commit = confirm['path'], confirm['commit_sha']
    return ((path, commit) in EXTRA or
            (path in HISTORICAL and commit == HISTORICAL[path][0]))


def verify_original(git, receipt_raw, snapshot_raw, transaction, transition, parse):
    """Integrate only the observed historical index artifacts, not custody."""
    confirm = transaction['confirm']
    need(applies(MANIFEST, confirm), 'tw_historical_transaction_scope')
    semantic_commit = confirm['commit_sha']
    extra = EXTRA.get((confirm['path'], semantic_commit))
    index_commit = extra[0] if extra else HISTORICAL[confirm['path']][1]
    need(transaction['index_commit'] == transition['index_commit'] == index_commit,
         'tw_historical_index_commit')
    need(transition['status'] == 'new_or_changed_verified_registration', 'tw_index_transition_required')
    semantic_raw = git.read(confirm['path'], semantic_commit)
    index_blob = blob(git.read(MANIFEST, index_commit))
    parent_blob = blob(git.read(MANIFEST, transition['index_parent']))
    if extra:
        need((index_blob, parent_blob, blob(semantic_raw)) == extra[1:],
             'tw_exact_transaction_blob_pins')
    result = verify_candidate(receipt_raw, snapshot_raw, semantic_raw, confirm,
                              manifest_path=MANIFEST, index_commit=index_commit,
                              index_blob=index_blob, parent_blob=parent_blob,
                              semantic_commit=semantic_commit, semantic_blob=blob(semantic_raw),
                              index_pointer=transition['index_pointer'], parse=parse)
    result.update(status='consistent_original_index_artifacts',
                  receipt_prior_blob=parent_blob, receipt_prior_blob_checked=True)
    return result
