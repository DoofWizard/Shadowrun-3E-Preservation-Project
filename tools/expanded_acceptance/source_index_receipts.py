"""Exact original receipt schemas for M&M and Cannon Companion.

The caller must verify the original snapshot, independent custody, and actual
Git registration transition. This adapter does not establish those facts.
"""
import hashlib
import re


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pin(value, length=40):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{%d}' % length, value) is not None


MM = 'sources/manifests/M&M.yml'
CC = 'sources/manifests/CannonCompanion.yml'
MM_SOURCE = 'source.mm'
CC_SOURCE = 'source.cc'
MM_SHA = '6d4e25208e8ee3b8b8b05a7f9308ccdbf5a73f090f4d0b32a0916457a9dc5ec8'
CC_SHA = '7b979ed358aaa23bbe68eb95a0887b1315f302bedd6bcc04df00d8d68fbd84a4'
MM_SHORT = {'status', 'path', 'commit', 'blob', 'branch_and_commit_readbacks_equal', 'exact_local_proposal_match'}
MM_FULL = {'status', 'source', 'path', 'record_id', 'semantic_commit', 'semantic_blob', 'manifest_commit', 'manifest_blob', 'manifest_sha256', 'branch_and_commit_readback_equal', 'exact_index_proposal_readback_equal', 'global_contiguous_page_credit', 'blob_sha', 'commit_sha'}
CC_FULL = {'semantic_commit', 'semantic_blob', 'index_commit', 'index_blob', 'exact_live_readback', 'exact_commit_readback', 'path', 'record_id', 'record_path', 'status', 'source', 'manifest_commit', 'manifest_blob', 'source_pdf_sha256', 'commit_sha', 'blob_sha', 'prior_blob', 'exact_committed_and_live_bytes_match', 'commit_readback_blob', 'live_readback_blob'}


CC_SUT_PATH = 'rules/combat/cannon-companion-small-unit-tactics-last-action-p105-106.yml'
CC_SUT_ID = 'rule.combat.cannon-companion-small-unit-tactics-last-action-p105-106'
CC_SUT_KEYS = {'catalog', 'confirm', 'confirm_exit', 'counts', 'date', 'index', 'mode',
               'prepare_recheck', 'prior_archive_readback', 'prior_journal_sha256',
               'prior_original_visual_review_reused', 'recovery_decide', 'semantic_create',
               'source', 'source_bytes', 'source_sha256', 'source_verify', 'start_head', 'transport'}


def cc_sut_receipt(receipt, snapshot, confirm, parent_blob):
    """Exact original nested SUT transaction receipt, not a new attestation."""
    require(set(receipt) == CC_SUT_KEYS, 'cc_sut_receipt_fields')
    require(confirm['path'] == CC_SUT_PATH and confirm['record_id'] == CC_SUT_ID and
            confirm.get('printed_pages') == '105-106' and confirm.get('pdf_pages') == '106-107',
            'cc_sut_record_scope')
    require(receipt['source'] == CC_SOURCE and receipt['catalog'] == 'FASA7908' and
            receipt['source_sha256'] == CC_SHA and type(receipt['source_bytes']) is int and
            receipt['source_bytes'] == 80954335, 'cc_sut_source_identity')
    require(receipt['confirm'] == confirm and type(receipt['confirm_exit']) is int and
            receipt['confirm_exit'] == 0, 'cc_sut_confirm_mismatch')
    prep, source, sem, idx = (receipt[k] for k in ('prepare_recheck', 'source_verify', 'semantic_create', 'index'))
    require(isinstance(prep, dict) and set(prep) == {'exact_plan_fields', 'exit'} and
            prep['exact_plan_fields'] is True and type(prep['exit']) is int and prep['exit'] == 0,
            'cc_sut_prepare_missing')
    require(isinstance(source, dict) and set(source) == {'command', 'exit', 'seconds', 'status'} and
            type(source['exit']) is int and source['exit'] == 0 and source['status'] == 'source_pdf_hash_verified',
            'cc_sut_source_verify_missing')
    require(isinstance(sem, dict) and set(sem) == {'commit', 'exact_readback', 'readback_bytes', 'readback_seconds', 'seconds'} and
            sem['commit'] == confirm['commit_sha'] and sem['exact_readback'] is True and
            type(sem['readback_bytes']) is int and sem['readback_bytes'] > 0, 'cc_sut_semantic_readback')
    require(isinstance(idx, dict) and set(idx) == {'after_blob', 'before_blob', 'commit', 'exact_commit_and_live_readback', 'readback_seconds', 'write_seconds'} and
            idx['exact_commit_and_live_readback'] is True, 'cc_sut_index_readback')
    require(pin(parent_blob) and idx['before_blob'] == parent_blob, 'cc_sut_parent_blob_mismatch')
    require(pin(idx['commit']) and pin(idx['after_blob']) and
            hashlib.sha1(f'blob {len(snapshot)}\0'.encode() + snapshot).hexdigest() == idx['after_blob'],
            'cc_sut_snapshot_blob_mismatch')
    counts = receipt['counts']
    expected = {'accepted_books': 0, 'confirmed_indexed_transactions': 1, 'global_pages': 0,
                'independent_acceptance': 0, 'new_unique_mechanical_qualifications_published': 1}
    require(isinstance(counts, dict) and counts == expected and all(type(v) is int for v in counts.values()),
            'cc_sut_counts_mismatch')
    require(receipt['prior_archive_readback'] == 'byte-identical' and pin(receipt['prior_journal_sha256'], 64),
            'cc_sut_prior_archive_pin')
    return idx['commit'], idx['after_blob'], CC, idx['before_blob'], 'cc-sut-nested-index-receipt/v1'


def adapt(receipt, snapshot, manifest_path, confirm, parent_blob):
    """Normalize a recognized *exact* schema, never synthesize attestations."""
    require(manifest_path in (MM, CC), 'source_index_unsupported_manifest')
    source, source_sha = (MM_SOURCE, MM_SHA) if manifest_path == MM else (CC_SOURCE, CC_SHA)
    require(isinstance(confirm, dict) and confirm.get('protocol') == 'sr3-gate/v1' and confirm.get('status') == 'verified', 'source_index_verified_confirm_required')
    require(confirm.get('source') == source and confirm.get('pdf_sha256') == source_sha, 'source_index_original_identity_mismatch')
    for key in ('commit_sha', 'readback_blob_sha'):
        require(pin(confirm.get(key)), 'source_index_semantic_pin_required:' + key)
    require(confirm.get('expected_blob_sha') == confirm['readback_blob_sha'], 'source_index_confirm_blob_mismatch')
    for key in ('path', 'record_id'):
        require(isinstance(confirm.get(key), str) and bool(confirm[key]), 'source_index_record_identity_required:' + key)
    if manifest_path == CC and confirm['path'] == CC_SUT_PATH and isinstance(receipt, dict) and 'index' in receipt:
        return cc_sut_receipt(receipt, snapshot, confirm, parent_blob)
    require(isinstance(receipt, dict) and receipt.get('status') == 'indexed', 'source_index_original_status_required')
    keys = set(receipt)
    if manifest_path == MM and keys == MM_SHORT:
        require(receipt['path'] == manifest_path and receipt['branch_and_commit_readbacks_equal'] is True and receipt['exact_local_proposal_match'] is True, 'source_index_mm_original_readback_missing')
        commit, blob = receipt['commit'], receipt['blob']
        prior, schema = None, 'mm-reservoir-index-receipt/v1'
    elif manifest_path == MM and keys == MM_FULL:
        require(receipt['source'] == source and receipt['path'] == confirm['path'] and receipt['record_id'] == confirm['record_id'], 'source_index_mm_record_identity_mismatch')
        require((receipt['semantic_commit'], receipt['semantic_blob']) == (confirm['commit_sha'], confirm['readback_blob_sha']), 'source_index_semantic_identity_mismatch')
        require(receipt['branch_and_commit_readback_equal'] is True and receipt['exact_index_proposal_readback_equal'] is True, 'source_index_mm_original_readback_missing')
        require(type(receipt['global_contiguous_page_credit']) is int and receipt['global_contiguous_page_credit'] == 0, 'source_index_mm_global_credit_mismatch')
        require(receipt['manifest_sha256'] == hashlib.sha256(snapshot).hexdigest(), 'source_index_mm_snapshot_digest_mismatch')
        commit, blob = receipt['manifest_commit'], receipt['manifest_blob']
        require((receipt['commit_sha'], receipt['blob_sha']) == (commit, blob), 'source_index_conflicting_aliases')
        prior, schema = None, 'mm-device-index-receipt/v1'
    elif manifest_path == CC and keys == CC_FULL:
        require(receipt['source'] == source and receipt['source_pdf_sha256'] == source_sha and receipt['path'] == manifest_path and receipt['record_path'] == confirm['path'] and receipt['record_id'] == confirm['record_id'], 'source_index_cc_record_identity_mismatch')
        require((receipt['semantic_commit'], receipt['semantic_blob']) == (confirm['commit_sha'], confirm['readback_blob_sha']), 'source_index_semantic_identity_mismatch')
        require(all(receipt[k] is True for k in ('exact_live_readback', 'exact_commit_readback', 'exact_committed_and_live_bytes_match')), 'source_index_cc_original_readback_missing')
        commit, blob = receipt['index_commit'], receipt['index_blob']
        require((receipt['manifest_commit'], receipt['manifest_blob']) == (commit, blob) and (receipt['commit_sha'], receipt['blob_sha']) == (commit, blob) and receipt['commit_readback_blob'] == receipt['live_readback_blob'] == blob, 'source_index_conflicting_aliases')
        prior, schema = receipt['prior_blob'], 'cc-index-receipt/v1'
        require(pin(parent_blob) and prior == parent_blob, 'source_index_cc_parent_blob_mismatch')
    elif manifest_path == CC and keys == {'blob_sha', 'commit_readback_blob', 'commit_sha', 'exact_committed_and_live_bytes_match', 'live_readback_blob', 'manifest_blob', 'manifest_commit', 'manifest_path', 'path', 'prior_blob', 'readback', 'record_id', 'semantic_blob', 'semantic_commit', 'status'}:
        require(receipt['manifest_path'] == receipt['path'] == manifest_path and receipt['record_id'] == confirm['record_id'], 'source_index_cc_record_identity_mismatch')
        require((receipt['semantic_commit'], receipt['semantic_blob']) == (confirm['commit_sha'], confirm['readback_blob_sha']), 'source_index_semantic_identity_mismatch')
        require(receipt['exact_committed_and_live_bytes_match'] is True and receipt['readback'] == 'exact', 'source_index_cc_original_readback_missing')
        commit, blob = receipt['manifest_commit'], receipt['manifest_blob']
        require((receipt['commit_sha'], receipt['blob_sha']) == (commit, blob) and receipt['commit_readback_blob'] == receipt['live_readback_blob'] == blob, 'source_index_conflicting_aliases')
        prior, schema = receipt['prior_blob'], 'cc-maneuver-index-receipt/v1'
        require(pin(parent_blob) and prior == parent_blob, 'source_index_cc_parent_blob_mismatch')
    else:
        raise ValueError('source_index_unsupported_receipt_schema')
    require(pin(commit) and pin(blob), 'source_index_index_pin_required')
    return commit, blob, manifest_path, prior, schema
