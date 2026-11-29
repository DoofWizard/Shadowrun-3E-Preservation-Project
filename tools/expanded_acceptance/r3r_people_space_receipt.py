"""Diagnostic for the observed FanPro10662 People Space replacement receipt.

This binds the current original archives to exact Git snapshots, not the
predecessor's original receipt custody. Never use it as an acceptance verdict.
"""
import io
import json
import re
import zipfile

from r3r_replacement_receipts import SOURCE, SHA, REGS, blob, sha, same

PATH = 'rules/vehicles/r3-revised-design-facilities-p119-120.yml'
ID = 'rule.vehicles.r3-revised-design-facilities-p119-120'
KEY = 'people_space_voluntary_reallocation_correction_2026_11_29'
MEMBERS = {'source-review.json', 'baseline.yml', 'candidate.yml', 'plan.json', 'prior-record.json'}


def need(ok, code):
    if not ok:
        raise ValueError('r3r_people_space_' + code)


def unique(items):
    out = {}
    for k, v in items:
        need(k not in out, 'duplicate_json_key')
        out[k] = v
    return out


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique)


def archive(raw, names):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries = z.infolist()
        need(len(entries) == len(names) and set(z.namelist()) == names,
             'archive_members')
        need(all(not e.is_dir() and not e.flag_bits & 1 for e in entries)
             and sum(e.file_size for e in entries) <= 8 * 1024 * 1024,
             'archive_limits')
        need(z.testzip() is None, 'archive_integrity')
        return {n: z.read(n) for n in names}


def verify(prewrite, completed, before_raw, after_raw, predecessor_index_raw,
           predecessor_candidate, *, pins, parse):
    """Check actual original current archives against independent Git pins.

    Caller supplies the strict YAML parser and independently checked semantic,
    index and predecessor commits/blobs. Actual Git ancestry, source review,
    original predecessor journals and independent custody remain separate.
    """
    for k in ('semantic', 'semantic_blob', 'index', 'before_blob', 'after_blob',
              'old_semantic', 'old_blob', 'old_index', 'old_index_blob'):
        need(isinstance(pins.get(k), str) and re.fullmatch('[0-9a-f]{40}', pins[k]), 'pin:' + k)
    need((blob(before_raw), blob(after_raw), blob(predecessor_index_raw), blob(predecessor_candidate)) ==
         (pins['before_blob'], pins['after_blob'], pins['old_index_blob'], pins['old_blob']), 'git_bytes')
    pre = archive(prewrite, MEMBERS)
    post = archive(completed, MEMBERS | {'confirm.json', 'index-receipt.json', 'indexed-manifest.yml'})
    need(all(pre[k] == post[k] for k in MEMBERS), 'archive_pair_mismatch')
    need(post['indexed-manifest.yml'] == after_raw, 'index_snapshot_bytes')
    candidate, baseline = pre['candidate.yml'], pre['baseline.yml']
    plan, confirm = decode(pre['plan.json']), decode(post['confirm.json'])
    need(plan.get('status') == 'preflighted' and plan.get('protocol') == 'sr3-gate/v1'
         and (plan.get('source'), plan.get('pdf_sha256'), plan.get('record_id'), plan.get('path'),
              plan.get('printed_pages'), plan.get('pdf_pages')) == (SOURCE, SHA, ID, PATH, '119-120', '121-122'), 'plan_scope')
    need(blob(candidate) == pins['semantic_blob'] == plan.get('expected_blob_sha')
         and sha(candidate) == plan.get('candidate_sha256'), 'candidate_bytes')
    need(same(confirm, {**plan, 'status': 'verified', 'commit_sha': pins['semantic'],
                        'readback_blob_sha': pins['semantic_blob']}), 'confirm_plan_mismatch')
    need(same(decode(pre['prior-record.json']), parse(predecessor_candidate)), 'predecessor_record_mismatch')
    before, after, historical = map(parse, (before_raw, after_raw, predecessor_index_raw))
    identity = {'id': SOURCE, 'source_pdf_sha256': SHA, 'catalog_number': 'FanPro10662',
                'edition': 'Shadowrun Third Edition', 'publisher': 'FanPro'}
    need(all(isinstance(d, dict) and all(d.get(k) == v for k, v in identity.items())
             for d in (before, after, historical)), 'source_identity')
    need(KEY not in before and KEY in after, 'correction_section')
    need(same({k:v for k,v in before.items() if k != REGS},
              {k:v for k,v in after.items() if k not in (REGS, KEY)}), 'unrelated_manifest_change')
    old, new, initial = (d.get(REGS) for d in (before, after, historical))
    need(all(isinstance(x, list) and all(isinstance(r, dict) for r in x)
             for x in (old, new, initial)) and len(old) == len(new), 'registration_count')
    def matches(rows):
        return [i for i,r in enumerate(rows) if r.get('id') == ID or r.get('path') == PATH]
    loc = matches(old)
    need(len(loc) == 1 and matches(new) == loc and len(matches(initial)) == 1, 'unique_registration')
    i = loc[0]
    need(all(same(a,b) for j,(a,b) in enumerate(zip(old,new)) if j != i), 'unrelated_registration_change')
    need(same(old[i], initial[matches(initial)[0]]), 'predecessor_registration')
    common = {'id': ID, 'path': PATH, 'range_printed': [119,120], 'range_pdf': [121,122],
              'content_class': 'rule_exact', 'original_source_sha256': SHA, 'gate': 'verified',
              'contiguous_advance': False}
    expected_old = {**common, 'commit': pins['old_semantic'], 'blob': pins['old_blob'],
                    'candidate_sha256': sha(predecessor_candidate)}
    need(all(k in old[i] and same(old[i][k], v) for k,v in expected_old.items())
         and pins['old_blob'] != pins['semantic_blob'], 'old_registration_identity')
    expected_new = {**common, 'commit': pins['semantic'], 'blob': pins['semantic_blob'],
                    'baseline_sha256': sha(baseline), 'candidate_sha256': sha(candidate),
                    'immutable_sha256': confirm['immutable_sha256']}
    need(same(new[i], expected_new), 'current_registration_identity')
    section = after[KEY]
    expected_section = {'prior_verified_registration': old[i], 'current_commit': pins['semantic'],
                        'current_blob': pins['semantic_blob'], 'source_verification_manifest_blob': pins['before_blob'],
                        'source_pdf_verification': 'source_pdf_hash_verified', 'prewrite_archive_sha256': sha(prewrite),
                        'gate': 'verified', 'new_record_count': 0, 'corrected_mechanical_fields': 1,
                        'global_page_credit': 0, 'acceptance': 'coverage_only'}
    need(isinstance(section, dict) and set(section) == set(expected_section) | {'correction'}
         and all(same(section[k],v) for k,v in expected_section.items())
         and isinstance(section['correction'], str) and section['correction'].strip(), 'preserved_history')
    receipt = decode(post['index-receipt.json'])
    expected_receipt = {'semantic_commit': pins['semantic'], 'semantic_blob': pins['semantic_blob'],
                        'semantic_historical_and_live_readback_match': True, 'index_commit': pins['index'],
                        'index_blob': pins['after_blob'], 'index_historical_and_live_readback_match': True,
                        'indexed_manifest_sha256': sha(after_raw), 'prewrite_sha256': sha(prewrite),
                        'new_record_count': 0, 'corrected_mechanical_fields': 1, 'global_page_credit': 0}
    need(same(receipt, expected_receipt), 'receipt_schema_or_pin')
    return {'status': 'consistent_current_replacement_artifacts', 'index_pointer': f'/{REGS}/{i}',
            'index_commit': pins['index'], 'predecessor_index_commit': pins['old_index'],
            'prior_original_receipts_required': True, 'formal_acceptance': False}
