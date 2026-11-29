"""Read-only adapter for the observed FASA7125 framework index receipts.

This is a byte-consistency diagnostic, not a custody attestation, proof of
Git ancestry, successor-chain acceptance, or independent book verdict.
"""
import hashlib
import re

MANIFEST = 'sources/manifests/CorporateDownload.yml'
SOURCE = 'source.fasa-7125'
SOURCE_SHA = '7f21e6e6abe689141514fa13b3c843384634aa5b100ea4edf4be4fda6134b44c'
RECORD = 'reference.corporate.corporate-download-framework'
PATH = 'references/corporate/corporate-download-framework.yml'
SCOPES = {
    'framework_chapter_campaign_conditions_2026_11_29': ([9, 14], [11, 16]),
    'framework_introduction_and_governance_correction_2026_11_29': ([5, 21, 23], [6, 24, 26]),
    'framework_qualifier_correction_2026_11_29': ([11, 13, 21], [13, 15, 24]),
}
QUALIFIER_KEY = 'framework_qualifier_correction_2026_11_29'
QUALIFIER_METHOD = 'fresh exact commit and main readbacks independently Git blob hashed in connector runtime; both match local prepared bytes'
KEYS = {'semantic_commit', 'semantic_blob', 'semantic_readback_bytes',
        'index_commit', 'index_blob', 'index_readback_bytes',
        'actual_readback_exact', 'index_sha256'}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def is_hex(value, n):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{' + str(n) + '}', value) is not None


def adapt(receipt, snapshot, manifest_path, confirm, *, parse, semantic_bytes):
    """Authenticate observed receipt shape against original manifest bytes.

    Caller supplies historical snapshot and independently verified semantic
    confirmation and exact original Git semantic bytes.
    The outer checker still requires independent receipt custody and ancestry.
    """
    require(manifest_path == MANIFEST, 'cd_index_manifest_mismatch')
    require(isinstance(receipt, dict) and set(receipt) in (KEYS, KEYS | {'method'}),
            'cd_index_receipt_shape')
    require(receipt['actual_readback_exact'] is True, 'cd_index_readback_required')
    require(all(is_hex(receipt[k], 40) for k in ('semantic_commit', 'semantic_blob', 'index_commit', 'index_blob'))
            and is_hex(receipt['index_sha256'], 64), 'cd_index_receipt_pins')
    require(all(type(receipt[k]) is int and receipt[k] > 0 for k in ('semantic_readback_bytes', 'index_readback_bytes')),
            'cd_index_receipt_byte_counts')
    require(len(snapshot) == receipt['index_readback_bytes'] and sha(snapshot) == receipt['index_sha256']
            and blob(snapshot) == receipt['index_blob'], 'cd_index_snapshot_mismatch')
    require(isinstance(confirm, dict) and confirm.get('protocol') == 'sr3-gate/v1'
            and confirm.get('status') == 'verified' and confirm.get('source') == SOURCE
            and confirm.get('pdf_sha256') == SOURCE_SHA and confirm.get('record_id') == RECORD
            and confirm.get('path') == PATH and confirm.get('printed_pages') == '5-30'
            and confirm.get('pdf_pages') == '6-33', 'cd_index_confirm_scope')
    require(confirm.get('commit_sha') == receipt['semantic_commit']
            and confirm.get('readback_blob_sha') == confirm.get('expected_blob_sha') == receipt['semantic_blob']
            and is_hex(confirm.get('candidate_sha256'), 64) and is_hex(confirm.get('immutable_sha256'), 64),
            'cd_index_confirm_identity')
    require(isinstance(semantic_bytes, bytes) and len(semantic_bytes) == receipt['semantic_readback_bytes']
            and sha(semantic_bytes) == confirm['candidate_sha256']
            and blob(semantic_bytes) == receipt['semantic_blob'], 'cd_index_semantic_bytes_mismatch')
    doc = parse(snapshot)
    require(isinstance(doc, dict) and doc.get('id') == SOURCE and doc.get('catalog_number') == 'FASA7125'
            and doc.get('publisher') == 'FASA' and doc.get('edition') == 'SR3'
            and doc.get('source_pdf_sha256') == SOURCE_SHA and type(doc.get('physical_pdf_pages')) is int
            and doc['physical_pdf_pages'] == 151, 'cd_index_manifest_source_identity')
    matches = [(k, v) for k, v in doc.items() if isinstance(v, dict)
               and v.get('semantic_commit') == receipt['semantic_commit']]
    require(len(matches) == 1 and matches[0][0] in SCOPES, 'cd_index_registration_missing_or_duplicate')
    key, entry = matches[0]
    printed, pdf = SCOPES[key]
    require((key == QUALIFIER_KEY and set(receipt) == KEYS | {'method'}
             and receipt['method'] == QUALIFIER_METHOD)
            or (key != QUALIFIER_KEY and set(receipt) == KEYS),
            'cd_index_receipt_scope_shape')
    expected_keys = {'source', 'source_pdf_sha256', 'exact_verified_input_manifest_blob', 'actual_verify_source',
                     'record', 'path', 'printed', 'pdf', 'prior_blob', 'semantic_commit', 'semantic_blob',
                     'candidate_sha256', 'immutable_sha256', 'prewrite_archive_sha256', 'confirmation',
                     'corrected_campaign_condition_groups', 'disposition', 'new_global_contiguous_pages'}
    if key == 'framework_introduction_and_governance_correction_2026_11_29':
        expected_keys.add('corrected_attribution')
    require(set(entry) == expected_keys, 'cd_index_registration_shape')
    require(is_hex(entry['exact_verified_input_manifest_blob'], 40) and is_hex(entry['prior_blob'], 40)
            and is_hex(entry['prewrite_archive_sha256'], 64), 'cd_index_registration_pins')
    require(entry.get('record') == RECORD and entry.get('path') == PATH and entry.get('source') == SOURCE
            and entry.get('source_pdf_sha256') == SOURCE_SHA and entry.get('actual_verify_source') == 'source_pdf_hash_verified'
            and entry.get('confirmation') == 'verified' and entry.get('semantic_blob') == receipt['semantic_blob']
            and entry.get('candidate_sha256') == confirm['candidate_sha256']
            and entry.get('immutable_sha256') == confirm['immutable_sha256']
            and entry.get('printed') == printed and entry.get('pdf') == pdf
            and all(type(v) is int for v in entry['printed'] + entry['pdf'])
            and type(entry.get('new_global_contiguous_pages')) is int and entry['new_global_contiguous_pages'] == 0,
            'cd_index_registration_scope_or_identity')
    return receipt['index_commit'], receipt['index_blob'], manifest_path, None, 'cd-framework-index-receipt/v1'
