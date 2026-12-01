"""Exact archived SOTA63 November 28 example/Dowsing index receipts only.

This adapter does not attest historical custody, original review, or acceptance.
"""
import re

from index_transition import _identity, _gate, _registrations
from inline_index_receipt import require, blob

MANIFEST = 'sources/manifests/StateOfTheArt2063.yml'
SOURCE = 'source.fanpro-10664'
PDF_SHA = 'a49f6c0030ed18e8541a7d45ca2a263ada608e6a22689287a4d234caa471265a'
RECORDS = {
    'options/magic/metamagic-absorption.yml': (
        'option.magic.metamagic-absorption', '52', '53', [52, 52], [53, 53],
        'charmed_life_absorption_example_correction_2026_11_28', [52, 52], [53, 53]),
    'options/magic/metamagic-filtering.yml': (
        'option.magic.metamagic-filtering', '52-53', '53-54', [52, 53], [53, 54],
        'charmed_life_filtering_example_correction_2026_11_28', [53, 53], [54, 54]),
    'entities/skills/dowsing.yml': (
        'entity.skill.dowsing', '53', '54', [53, 53], [54, 54],
        'charmed_life_dowsing_use_correction_2026_11_28', [53, 53], [54, 54]),
}
KEYS = {'manifest', 'index_commit', 'manifest_blob', 'commit_readback_exact',
        'live_readback_exact', 'semantic_commit', 'semantic_blob'}


def pin(value, length=40):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{%d}' % length, value) is not None


def exact(actual, expected):
    return type(actual) is type(expected) and (all(type(a) is type(b) and a == b
        for a, b in zip(actual, expected)) and len(actual) == len(expected)
        if isinstance(expected, list) else actual == expected)


def adapt(r, snapshot, manifest_path, confirm, parent_blob, parse):
    require(manifest_path == MANIFEST and set(r) == KEYS, 'sota63_example_receipt_shape')
    require(r['manifest'] == 'live/' + MANIFEST and
            r['commit_readback_exact'] is True and r['live_readback_exact'] is True,
            'sota63_example_original_readback_required')
    require(all(pin(r[k]) for k in ('index_commit', 'manifest_blob', 'semantic_commit', 'semantic_blob'))
            and pin(parent_blob), 'sota63_example_external_pins_required')
    require(isinstance(confirm, dict) and confirm.get('protocol') == 'sr3-gate/v1'
            and confirm.get('status') == 'verified' and confirm.get('source') == SOURCE
            and confirm.get('pdf_sha256') == PDF_SHA, 'sota63_example_confirm_identity')
    path = confirm.get('path')
    require(path in RECORDS, 'sota63_example_unsupported_record')
    rid, p, q, pr, qr, correction, cp, cq = RECORDS[path]
    require((confirm.get('record_id'), confirm.get('printed_pages'), confirm.get('pdf_pages')) == (rid, p, q)
            and r['semantic_commit'] == confirm.get('commit_sha')
            and r['semantic_blob'] == confirm.get('readback_blob_sha') == confirm.get('expected_blob_sha')
            and all(pin(confirm.get(k), 64) for k in ('candidate_sha256', 'immutable_sha256')),
            'sota63_example_semantic_binding')
    m = parse(snapshot)
    require(isinstance(m, dict) and all(m.get(k) == v for k, v in {
        'id': SOURCE, 'catalog_number': 'FanPro10664', 'publisher': 'FanPro',
        'edition': 'SR3', 'source_pdf_sha256': PDF_SHA}.items()), 'sota63_example_source_snapshot')
    section = m.get('postscan_verified_mechanics_recovery')
    require(isinstance(section, dict) and section.get('source_pdf_sha256') == PDF_SHA
            and isinstance(section.get('verified_semantic_records'), list), 'sota63_example_registration_section')
    rows = section['verified_semantic_records']
    selected = [e for e in rows if isinstance(e, dict) and (e.get('id') == rid or e.get('path') == path)]
    identity = (rid, path, r['semantic_commit'], r['semantic_blob'])
    require(len(selected) == 1 and _identity(selected[0]) == identity
            and _gate(selected[0]) == 'verified'
            and list(_registrations(m, identity)).count((identity, 'verified')) == 1,
            'sota63_example_registration_identity')
    e = selected[0]
    require(exact(e.get('range_printed'), pr) and exact(e.get('range_pdf'), qr)
            and e.get('content_class') == 'character_option' and e.get('contiguous_advance') is False,
            'sota63_example_registration_scope')
    c = m.get(correction)
    require(isinstance(c, dict) and all(exact(c.get(k), v) for k, v in {
        'record': rid, 'path': path, 'printed': cp, 'pdf': cq, 'original_pdf_sha256': PDF_SHA,
        'semantic_commit': r['semantic_commit'], 'semantic_blob': r['semantic_blob'],
        'candidate_sha256': confirm['candidate_sha256'], 'immutable_sha256': confirm['immutable_sha256'],
        'confirmation': 'verified', 'new_global_contiguous_pages': 0}.items()), 'sota63_example_correction_binding')
    if 'previous_manifest_blob' in c:
        require(c['previous_manifest_blob'] == parent_blob, 'sota63_example_parent_mismatch')
    require(blob(snapshot) == r['manifest_blob'], 'sota63_example_snapshot_blob_mismatch')
    # The receipt itself has no parent field. Do not invent a receipt pin.
    return r['index_commit'], r['manifest_blob'], MANIFEST, None, 'sota63-example-index-readback/v1'
