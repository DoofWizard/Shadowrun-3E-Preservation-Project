"""Bounded read-only diagnostic for two actual FanPro10662 replacement receipts.

Pins must come from independently authenticated Git commit/path observations.
Does not certify predecessor custody, full ancestry, original image review,
editorial independence, or book acceptance; never issues a new gate receipt.
"""
import hashlib
import io
import json
import re
import zipfile

SOURCE = 'source.fanpro-10662'
SOURCE_SHA = '88c3670ad4f39efebb1ee0545c222e4153bc4a5e1114e138e063e4f845a36909'
MANIFEST = 'sources/manifests/Rigger3Revised.yml'
REGS = 'verified_semantic_records'
SPECS = {
    'equipment/vehicles/r3-revised-nightglider-stats-p181.yml':
        ('nightglider_capacity_source_qualification_2026_11_30', 181, 183),
    'equipment/vehicles/r3-revised-zeppelin-catalogue-qualifiers-p192.yml':
        ('skyswimmer_classification_source_qualification_2026_11_30', 192, 194),
}


def require(ok, code):
    if not ok:
        raise ValueError('r3r_qualification_' + code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()


def same(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def unique_pairs(items):
    out = {}
    for key, value in items:
        require(key not in out, 'duplicate_json_key')
        out[key] = value
    return out


def read_json(raw):
    return json.loads(raw, object_pairs_hook=unique_pairs)


def archive(raw, members):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos = z.infolist()
        names = [i.filename for i in infos]
        require(len(names) == len(set(names)) and set(names) == members, 'zip_members')
        require(sum(i.file_size for i in infos) <= 8 * 1024 * 1024 and not any(i.flag_bits & 1 for i in infos), 'zip_limits')
        require(z.testzip() is None, 'zip_crc')
        return {name: z.read(name) for name in names}


PRE = {'prior.yml', 'review.json', 'journal/baseline.yml', 'journal/candidate.yml', 'journal/plan.json'}
POST = PRE | {'candidate.yml', 'baseline.yml', 'indexed-manifest.yml', 'index-receipt.json', 'journal/confirm.json'}


def verify(pre_raw, post_raw, before_raw, *, pins, parse):
    """Return bounded artifact consistency; parse must reject duplicate YAML keys."""
    for k in ('before_blob', 'after_blob', 'semantic_commit', 'semantic_blob', 'index_commit', 'prior_blob'):
        require(isinstance(pins.get(k), str) and re.fullmatch('[0-9a-f]{40}', pins[k]), 'pin:' + k)
    require(pins.get('index_parent') == pins['semantic_commit'] and pins.get('index_changed_paths') == [MANIFEST], 'index_transition')
    require(sha(pre_raw) == pins.get('pre_sha256') and sha(post_raw) == pins.get('post_sha256'), 'archive_pins')
    a, b = archive(pre_raw, PRE), archive(post_raw, POST)
    require(all(a[k] == b[k] for k in PRE), 'archive_journal_mismatch')
    require(b['candidate.yml'] == a['journal/candidate.yml'] and b['baseline.yml'] == a['journal/baseline.yml'], 'duplicate_member_mismatch')
    plan = read_json(a['journal/plan.json'])
    confirm = read_json(b['journal/confirm.json'])
    path = plan.get('path')
    require(path in SPECS and pins.get('semantic_changed_paths') == [path], 'path')
    key, printed, pdf = SPECS[path]
    require(plan.get('protocol') == 'sr3-gate/v1' and plan.get('status') == 'preflighted' and plan.get('source') == SOURCE and plan.get('pdf_sha256') == SOURCE_SHA, 'plan_source')
    require((plan.get('printed_pages'), plan.get('pdf_pages')) == (str(printed), str(pdf)), 'folio')
    require(plan.get('candidate_sha256') == sha(a['journal/candidate.yml']) and plan.get('expected_blob_sha') == blob(a['journal/candidate.yml']) == pins['semantic_blob'], 'candidate_bytes')
    expected_confirm = {**plan, 'status': 'verified', 'commit_sha': pins['semantic_commit'], 'readback_blob_sha': pins['semantic_blob']}
    require(same(confirm, expected_confirm), 'confirm_identity')
    require(blob(a['prior.yml']) == pins['prior_blob'], 'prior_bytes')
    after_raw = b['indexed-manifest.yml']
    require(blob(before_raw) == pins['before_blob'] and blob(after_raw) == pins['after_blob'], 'manifest_bytes')
    before, after = parse(before_raw), parse(after_raw)
    identity = {'id': SOURCE, 'source_pdf_sha256': SOURCE_SHA, 'catalog_number': 'FanPro10662', 'edition': 'Shadowrun Third Edition', 'publisher': 'FanPro'}
    require(all(all(d.get(k) == v for k,v in identity.items()) for d in (before, after)), 'manifest_source')
    require(key not in before and key in after and same({k:v for k,v in before.items() if k != REGS}, {k:v for k,v in after.items() if k not in (REGS,key)}), 'unrelated_manifest_change')
    old, new = before[REGS], after[REGS]
    require(isinstance(old,list) and isinstance(new,list) and len(old)==len(new), 'registration_count')
    matches = lambda rows: [i for i,r in enumerate(rows) if r.get('path')==path or r.get('id')==plan['record_id']]
    positions = matches(old)
    require(len(positions)==1 and matches(new)==positions, 'unique_registration')
    i = positions[0]
    require(all(same(x,y) for j,(x,y) in enumerate(zip(old,new)) if j != i), 'unrelated_registration_change')
    require(old[i]['blob'] == pins['prior_blob'] != pins['semantic_blob'], 'prior_registration')
    identity = {'id': plan['record_id'], 'path': path, 'range_printed': [printed,printed], 'range_pdf':[pdf,pdf], 'content_class':'equipment_stat', 'original_source_sha256':SOURCE_SHA, 'gate':'verified', 'contiguous_advance':False}
    require(all(same(old[i].get(k),v) for k,v in identity.items()), 'prior_registration_scope')
    expected = {**identity,'commit':pins['semantic_commit'],'blob':pins['semantic_blob'],'baseline_sha256':sha(a['journal/baseline.yml']),'candidate_sha256':plan['candidate_sha256'],'immutable_sha256':plan['immutable_sha256']}
    require(same(new[i],expected), 'new_registration')
    section = after[key]
    expected_section = {'prior_verified_registration':old[i], 'current_commit':pins['semantic_commit'],'current_blob':pins['semantic_blob'],'source_verification_manifest_blob':pins['before_blob'],'source_pdf_verification':'source_pdf_hash_verified','prewrite_archive_sha256':sha(pre_raw),'gate':'verified','new_record_count':0,'global_page_credit':0,'acceptance':'coverage_only'}
    require(all(k in section and same(section[k],v) for k,v in expected_section.items()), 'history_section')
    require(before.get('pending_normalization') == after.get('pending_normalization') == [], 'pending')
    expected_receipt = {'semantic_commit':pins['semantic_commit'],'semantic_blob':pins['semantic_blob'],'index_commit':pins['index_commit'],'manifest_blob':pins['after_blob'],'historical_and_live_exact_readback':True,'registrations':len(new),'pending':0,'global_page_credit':0}
    require(same(read_json(b['index-receipt.json']),expected_receipt), 'receipt_schema_or_pin')
    return {'status':'consistent_qualification_replacement_artifacts','path':path,'index_pointer':f'/{REGS}/{i}','prior_blob':pins['prior_blob'],'semantic_blob':pins['semantic_blob'],'index_commit':pins['index_commit'],'formal_acceptance':False,'predecessor_custody_established':False}
