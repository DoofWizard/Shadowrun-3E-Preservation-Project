"""Retained November 28 SOTA63 field-gear correction index receipt only.

Current-revision index consistency does not establish predecessor custody.
"""
from index_transition import _identity, _gate, _registrations
from inline_index_receipt import require, blob
from sota63_example_index_receipts import MANIFEST, SOURCE, PDF_SHA, pin, exact

PATH = 'equipment/sota63-mercenary-field-gear-p73-75.yml'
ID = 'equipment.sota63-mercenary-field-gear-p73-75'
CORRECTION = 'soldiers_field_gear_group_qualifications_2026_11_28'
PRIOR_COMMIT = 'f00a53d3e35720d1a505fba4341c928dbdfed43d'
PRIOR_BLOB = '90ce8a2be0c82076b4106d39cd604eb557d231dc'
KEYS = {'commit_sha', 'manifest_blob_sha', 'semantic_commit_sha', 'semantic_blob_sha',
        'exact_commit_and_live_content_match', 'status'}


def adapt(r, snapshot, manifest_path, confirm, parent_blob, parse):
    require(manifest_path == MANIFEST and set(r) == KEYS, 'sota63_gear_receipt_shape')
    require(r['status'] == 'indexed' and r['exact_commit_and_live_content_match'] is True,
            'sota63_gear_original_readback_required')
    require(all(pin(r[k]) for k in ('commit_sha', 'manifest_blob_sha', 'semantic_commit_sha', 'semantic_blob_sha'))
            and pin(parent_blob), 'sota63_gear_external_pins_required')
    require(isinstance(confirm, dict) and all(confirm.get(k) == v for k, v in {
        'protocol': 'sr3-gate/v1', 'status': 'verified', 'source': SOURCE, 'pdf_sha256': PDF_SHA,
        'path': PATH, 'record_id': ID, 'printed_pages': '73-75', 'pdf_pages': '74-76',
        'commit_sha': r['semantic_commit_sha'], 'readback_blob_sha': r['semantic_blob_sha'],
        'expected_blob_sha': r['semantic_blob_sha']}.items()) and
        all(pin(confirm.get(k), 64) for k in ('candidate_sha256', 'immutable_sha256')),
        'sota63_gear_confirm_binding')
    m = parse(snapshot)
    require(isinstance(m, dict) and all(m.get(k) == v for k, v in {
        'id': SOURCE, 'catalog_number': 'FanPro10664', 'publisher': 'FanPro',
        'edition': 'SR3', 'source_pdf_sha256': PDF_SHA}.items()), 'sota63_gear_source_snapshot')
    section = m.get('postscan_verified_mechanics_recovery')
    require(isinstance(section, dict) and section.get('source_pdf_sha256') == PDF_SHA
            and isinstance(section.get('verified_semantic_records'), list), 'sota63_gear_registration_section')
    rows = section['verified_semantic_records']
    selected = [e for e in rows if isinstance(e, dict) and (e.get('id') == ID or e.get('path') == PATH)]
    identity = (ID, PATH, r['semantic_commit_sha'], r['semantic_blob_sha'])
    require(len(selected) == 1 and _identity(selected[0]) == identity and _gate(selected[0]) == 'verified'
            and list(_registrations(m, identity)).count((identity, 'verified')) == 1,
            'sota63_gear_registration_identity')
    e = selected[0]
    require(exact(e.get('range_printed'), [73, 75]) and exact(e.get('range_pdf'), [74, 76])
            and e.get('content_class') == 'equipment_stat' and e.get('contiguous_advance') is False,
            'sota63_gear_registration_scope')
    c = m.get(CORRECTION)
    require(isinstance(c, dict) and all(exact(c.get(k), v) for k, v in {
        'record': ID, 'source': SOURCE, 'source_pdf_sha256': PDF_SHA,
        'actual_source_verification': 'source_pdf_hash_verified',
        'printed_pages': [73, 74, 75], 'physical_pdf_pages': [74, 75, 76],
        'prior_commit': PRIOR_COMMIT, 'prior_blob': PRIOR_BLOB,
        'semantic_commit': r['semantic_commit_sha'], 'semantic_blob': r['semantic_blob_sha'],
        'candidate_sha256': confirm['candidate_sha256'], 'immutable_sha256': confirm['immutable_sha256'],
        'confirmation': 'verified', 'new_global_contiguous_pages': 0}.items()), 'sota63_gear_correction_binding')
    require(blob(snapshot) == r['manifest_blob_sha'], 'sota63_gear_snapshot_blob_mismatch')
    # Prior semantic pins are preserved, not a recovered original predecessor receipt.
    return r['commit_sha'], r['manifest_blob_sha'], MANIFEST, None, 'sota63-field-gear-index-receipt/v1'
