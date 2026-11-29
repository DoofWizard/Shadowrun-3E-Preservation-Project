"""Read-only diagnostic for two observed R3R same-ID index replacements.

Not an acceptance gate: callers must separately establish original archive
custody, full Git ancestry, independent source/editorial review and gate replay.
"""
import hashlib
import json
import re

SOURCE = 'source.fanpro-10662'
SHA = '88c3670ad4f39efebb1ee0545c222e4153bc4a5e1114e138e063e4f845a36909'
REGS = 'verified_semantic_records'
BODY = 'rules/vehicles/r3-revised-body-nominal-mass-p61-62.yml'
GRID = 'rules/vehicles/r3-revised-gridlink-operation-p16.yml'
SPECS = {
    BODY: ('body9_nominal_mass_fidelity_correction_2026_11_28', [61, 62], [63, 64]),
    GRID: ('gridlink_billing_fidelity_correction_2026_11_28', [16, 16], [18, 18]),
}


def require(ok, code):
    if not ok:
        raise ValueError('r3r_replacement_' + code)


def blob(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def same(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def verify(receipt, old_receipt, before_raw, after_raw, old_index_raw,
           old_candidate, candidate, old_confirm, confirm, prewrite_raw,
           *, pins, parse):
    """Bind both archived registrations to externally observed exact Git pins."""
    path = confirm.get('path')
    require(path in SPECS and old_confirm.get('path') == path, 'path')
    key, printed, pdf = SPECS[path]
    require(all(c.get('source') == SOURCE and c.get('pdf_sha256') == SHA
                and c.get('protocol') == 'sr3-gate/v1' and c.get('status') == 'verified'
                and c.get('record_id') == confirm.get('record_id')
                for c in (old_confirm, confirm)), 'confirm_scope')
    for name in ('old_semantic', 'semantic', 'old_index', 'index', 'before_blob', 'after_blob', 'old_index_blob'):
        require(isinstance(pins.get(name), str) and re.fullmatch('[0-9a-f]{40}', pins[name]), 'external_pin:' + name)
    require((blob(before_raw), blob(after_raw), blob(old_index_raw)) ==
            (pins['before_blob'], pins['after_blob'], pins['old_index_blob']), 'manifest_bytes')
    before, after, historical = map(parse, (before_raw, after_raw, old_index_raw))
    identity = {'id': SOURCE, 'source_pdf_sha256': SHA, 'catalog_number': 'FanPro10662',
                'edition': 'Shadowrun Third Edition', 'publisher': 'FanPro'}
    require(all(all(doc.get(k) == v for k, v in identity.items())
                for doc in (before, after, historical)), 'source')
    require(key not in before and key in after, 'correction_section')
    require(same({k:v for k,v in before.items() if k != REGS},
                 {k:v for k,v in after.items() if k not in (REGS, key)}), 'unrelated_manifest_change')
    old, new, initial = before[REGS], after[REGS], historical[REGS]
    require(len(old) == len(new), 'registration_count')
    matches = lambda rows: [i for i,r in enumerate(rows) if r.get('path') == path or r.get('id') == confirm['record_id']]
    places = matches(old)
    require(len(places) == 1 and matches(new) == places and len(matches(initial)) == 1, 'unique_registration')
    i = places[0]
    require(all(same(a,b) for j,(a,b) in enumerate(zip(old,new)) if j != i), 'unrelated_registration_change')
    require(same(initial[matches(initial)[0]], old[i]), 'predecessor_registration')
    for row, c, raw, pin in ((old[i], old_confirm, old_candidate, 'old_semantic'), (new[i], confirm, candidate, 'semantic')):
        require(c['commit_sha'] == pins[pin] and c['expected_blob_sha'] == c['readback_blob_sha'] == blob(raw)
                and c['candidate_sha256'] == sha(raw), 'semantic_bytes')
        expected = {'id':c['record_id'], 'path':path, 'commit':pins[pin], 'blob':blob(raw), 'gate':'verified',
                    'range_printed':printed, 'range_pdf':pdf, 'content_class':'rule_exact', 'original_source_sha256':SHA,
                    'candidate_sha256':sha(raw), 'immutable_sha256':c['immutable_sha256'], 'contiguous_advance':False}
        require(all(k in row and same(row[k],v) for k,v in expected.items()), 'registration_identity')
    require(old[i]['blob'] != new[i]['blob'], 'unchanged_candidate')
    section = after[key]
    expected = {'prior_verified_registration':old[i], 'prior_index_commit':pins['old_index'],
                'prior_index_blob':pins['old_index_blob'], 'current_commit':pins['semantic'],
                'current_blob':blob(candidate), 'source_verification_manifest_blob':pins['before_blob'],
                'prewrite_archive_sha256':sha(prewrite_raw), 'gate':'verified', 'new_record_count':0, 'global_page_credit':0}
    require(all(k in section and same(section[k],v) for k,v in expected.items()), 'preserved_history')
    if path == BODY:
        require(old_receipt.get('index_commit') == pins['old_index'] and old_receipt.get('index_blob') == pins['old_index_blob'], 'old_receipt_pin')
        expected = {'semantic_commit':pins['semantic'], 'semantic_blob':blob(candidate),
                    'semantic_exact_historical_and_live_readback':True, 'manifest_before':pins['before_blob'],
                    'index_commit':pins['index'], 'index_blob':pins['after_blob'], 'index_exact_historical_and_live_readback':True,
                    'registrations_before':len(old), 'registrations_after':len(new), 'prior_registration_preserved':True,
                    'global_page_credit':0, 'prewrite_archive_sha256':sha(prewrite_raw)}
    else:
        require(old_receipt.get('index_commit') == pins['old_index'] and old_receipt.get('index_blob') == pins['old_index_blob'], 'old_receipt_pin')
        expected = {'commit_sha':pins['index'], 'blob_sha':pins['after_blob'], 'historical_live_readback_equal':True,
                    'registration_count':len(new), 'new_registrations':0, 'semantic_commit':pins['semantic'], 'semantic_blob':blob(candidate)}
    require(same(receipt, expected), 'receipt_schema_or_pin')
    return {'status':'consistent_replacement_index_artifacts', 'path':path, 'index_pointer':f'/{REGS}/{i}',
            'index_commit':pins['index'], 'prior_index_commit':pins['old_index'], 'formal_acceptance':False}
