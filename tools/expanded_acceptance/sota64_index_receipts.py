"""Exact archived SOTA2064 correction index receipt adapter.

Only the two observed Old World Magic receipt shapes are admitted. Caller
must still prove independent artifact custody and the actual Git transition.
"""
import hashlib
import re

MANIFEST = 'sources/manifests/StateOfTheArt2064.yml'
SOURCE = 'source.fanpro-25004'
PDF_SHA = 'b74cb698dd52ae232883b7fab8b66f4986b6bb996f5982b370aee3a445d86758'
RECORDS = {
    'rules/magic/sota64-neo-pagan-wicca-p122-124.yml': ('rule.magic.sota64-neo-pagan-wicca-p122-124', [122, 124], [123, 125]),
    'rules/magic/sota64-traditional-witches-charms-p125.yml': ('rule.magic.sota64-traditional-witches-charms-p125', [125, 125], [126, 126]),
}


def require(ok, code):
    if not ok:
        raise ValueError(code)


def pin(value, size=40):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{%d}' % size, value) is not None


def folios(span):
    return str(span[0]) if span[0] == span[1] else f'{span[0]}-{span[1]}'


def adapt(receipt, snapshot, manifest_path, confirm, *, parse):
    required = {'path', 'commit_sha', 'content_sha', 'blob_sha', 'live_and_committed_readbacks_equal'}
    require(manifest_path == MANIFEST and isinstance(receipt, dict) and set(receipt) == required,
            'sota64_index_receipt_schema_mismatch')
    require(receipt['path'] == MANIFEST and receipt['live_and_committed_readbacks_equal'] is True,
            'sota64_index_original_readback_missing')
    commit, blob = receipt['commit_sha'], receipt['blob_sha']
    require(pin(commit) and pin(blob) and receipt['content_sha'] == blob,
            'sota64_index_pin_or_alias_mismatch')
    require(hashlib.sha1(f'blob {len(snapshot)}\0'.encode() + snapshot).hexdigest() == blob,
            'sota64_index_snapshot_blob_mismatch')
    require(isinstance(confirm, dict) and confirm.get('protocol') == 'sr3-gate/v1' and
            confirm.get('status') == 'verified' and confirm.get('source') == SOURCE and
            confirm.get('pdf_sha256') == PDF_SHA, 'sota64_index_verified_source_required')
    path = confirm.get('path')
    require(isinstance(path, str) and path in RECORDS, 'sota64_index_record_path_unsupported')
    rid, printed, pdf = RECORDS[path]
    require(confirm.get('record_id') == rid and confirm.get('printed_pages') == folios(printed) and
            confirm.get('pdf_pages') == folios(pdf), 'sota64_index_record_scope_mismatch')
    require(all(pin(confirm.get(k)) for k in ('commit_sha', 'readback_blob_sha', 'expected_blob_sha')) and
            confirm['readback_blob_sha'] == confirm['expected_blob_sha'] and
            all(pin(confirm.get(k), 64) for k in ('candidate_sha256', 'immutable_sha256')),
            'sota64_index_confirm_pin_mismatch')
    doc = parse(snapshot)
    require(isinstance(doc, dict) and (doc.get('id'), doc.get('catalog_number'), doc.get('publisher'),
            doc.get('edition'), doc.get('source_pdf_sha256'), doc.get('physical_pdf_pages')) ==
            (SOURCE, 'FanPro25004', 'FanPro', 'SR3', PDF_SHA, 170), 'sota64_index_snapshot_identity_mismatch')
    regs = doc.get('verified_semantic_records')
    require(isinstance(regs, list), 'sota64_index_registration_inventory_missing')
    matches = [e for e in regs if isinstance(e, dict) and (e.get('id') == rid or e.get('path') == path)]
    require(len(matches) == 1, 'sota64_index_unique_registration_required')
    expected = {'id': rid, 'path': path, 'range_printed': printed, 'range_pdf': pdf,
                'content_class': 'rule_exact', 'commit': confirm['commit_sha'],
                'blob': confirm['readback_blob_sha'], 'gate': 'verified', 'contiguous_advance': False}
    entry = matches[0]
    require(set(entry) == set(expected) and all(type(entry[k]) is type(v) and entry[k] == v
            for k, v in expected.items()) and all(type(n) is int for n in entry['range_printed'] + entry['range_pdf']),
            'sota64_index_registration_mismatch')
    # The original compact receipt does not assert an index parent digest.
    # Full Git transition verification remains external; do not invent one.
    return commit, blob, MANIFEST, None, 'sota64-old-world-magic-index-receipt/v1'
