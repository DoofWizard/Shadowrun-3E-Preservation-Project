"""Read-only validation of retained original inline index receipts and snapshots.

Receipt custody must be independently pinned by the coordinator. A present-day
Git export is not an original archived local snapshot.
"""
import base64
import hashlib
import json
import re


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()


def pairs(items):
    out = {}
    for key, value in items:
        require(key not in out, 'inline_index_duplicate_receipt_key')
        out[key] = value
    return out


def artifact(a):
    require(isinstance(a, dict) and isinstance(a.get('original_locator'), str)
            and a['original_locator'].strip(), 'inline_index_original_locator_required')
    raw = base64.b64decode(a['bytes_base64'], validate=True)
    require(digest(raw) == a['sha256'], 'inline_index_artifact_digest_mismatch')
    return raw


def optempo_receipt(r, snapshot_raw, confirm, parent_blob, semantic_commit, semantic_blob):
    """The retained physical-only R3R worksheet receipt, not a page advance."""
    from validator import parse, R3R_SHEET_SOURCE, R3R_SHEET_PATH, R3R_SHEET_LABEL
    from index_transition import _identity, _gate, _registrations
    required = {'status', 'path', 'commit', 'blob', 'prior_blob', 'registration_pointer',
                'historical_live_content_equal', 'exact_proposal_blob_match', 'manifest_sha256',
                'semantic_commit', 'semantic_blob', 'range_printed', 'range_pdf',
                'global_pages_advanced', 'utc'}
    require(set(r) == required, 'optempo_receipt_fields')
    require(r['status'] == 'indexed' and r['historical_live_content_equal'] is True
            and r['exact_proposal_blob_match'] is True, 'optempo_receipt_readback')
    require(type(r['global_pages_advanced']) is int and r['global_pages_advanced'] == 0
            and r['range_printed'] == [] and r['range_pdf'] == [208, 208]
            and all(type(n) is int for n in r['range_pdf']), 'optempo_receipt_folios')
    require(isinstance(r['utc'], str) and r['utc'].strip(), 'optempo_receipt_timestamp')
    require(all(isinstance(x, str) and re.fullmatch(r'[0-9a-f]{40}', x)
                for x in (parent_blob, semantic_commit, semantic_blob)), 'optempo_external_pins')
    require(r['prior_blob'] == parent_blob, 'optempo_parent_blob_mismatch')
    require((r['semantic_commit'], r['semantic_blob']) == (semantic_commit, semantic_blob),
            'optempo_semantic_pin_mismatch')
    require(r['manifest_sha256'] == digest(snapshot_raw), 'optempo_snapshot_digest')
    source_sha = R3R_SHEET_SOURCE['sha256']
    record_id = 'rule.vehicles.r3-revised-optempo-record-sheet-conflict-pdf208'
    require(isinstance(confirm, dict) and confirm.get('protocol') == 'sr3-gate/v1'
            and confirm.get('status') == 'verified' and confirm.get('source') == R3R_SHEET_SOURCE['id']
            and confirm.get('pdf_sha256') == source_sha and confirm.get('path') == R3R_SHEET_PATH
            and confirm.get('record_id') == record_id and confirm.get('printed_pages') == R3R_SHEET_LABEL
            and confirm.get('pdf_pages') == '208', 'optempo_confirm_identity')
    require(confirm.get('commit_sha') == semantic_commit and
            confirm.get('expected_blob_sha') == confirm.get('readback_blob_sha') == semantic_blob,
            'optempo_confirm_semantic')
    m = parse(snapshot_raw)
    require(isinstance(m, dict) and m.get('id') == R3R_SHEET_SOURCE['id']
            and m.get('catalog_number') == R3R_SHEET_SOURCE['catalog']
            and m.get('edition') == 'Shadowrun Third Edition' and m.get('publisher') == 'FanPro'
            and m.get('source_pdf_sha256') == source_sha, 'optempo_manifest_identity')
    p = r['registration_pointer']
    require(isinstance(p, str) and re.fullmatch(r'/verified_semantic_records/(0|[1-9][0-9]*)', p),
            'optempo_registration_pointer')
    records = m.get('verified_semantic_records')
    require(isinstance(records, list) and p == f'/verified_semantic_records/{len(records)-1}',
            'optempo_registration_pointer')
    entry = records[-1]
    identity = (record_id, R3R_SHEET_PATH, semantic_commit, semantic_blob)
    require(isinstance(entry, dict) and _identity(entry) == identity and _gate(entry) == 'verified'
            and list(_registrations(m, identity)) == [(identity, 'verified')], 'optempo_registration_identity')
    require(entry.get('range_printed') == [] and entry.get('range_pdf') == [208, 208]
            and all(type(n) is int for n in entry['range_pdf'])
            and entry.get('original_printed_pages') == R3R_SHEET_LABEL
            and entry.get('content_class') == 'rule_exact' and entry.get('original_source_sha256') == source_sha
            and entry.get('contiguous_advance') is False, 'optempo_registration_folios')
    require(all(isinstance(entry.get(k), str) and re.fullmatch(r'[0-9a-f]{64}', entry[k])
                for k in ('baseline_sha256', 'candidate_sha256', 'immutable_sha256'))
            and all(entry[k] == confirm.get(k) for k in ('candidate_sha256', 'immutable_sha256')),
            'optempo_registration_digest')
    return r['commit'], r['blob'], r['path'], r['prior_blob'], 'r3r-optempo-physical-index-receipt/v1'


def sota64_focus_candidate_receipt(r, snapshot_raw, confirm, semantic_raw, index_pointer):
    """Validate the retained p68 index candidate and contemporaneous equality receipt.

    The receipt explicitly does not retain a separate raw connector capture.
    This is byte/registration corroboration, not independent archive custody.
    """
    from validator import parse, ptr
    from index_transition import _registrations
    source = 'source.fanpro-25004'
    source_sha = 'b74cb698dd52ae232883b7fab8b66f4986b6bb996f5982b370aee3a445d86758'
    path = 'rules/magic/sota64-adept-foci-p68.yml'
    record_id = 'rule.magic.sota64-adept-foci-p68'
    note = ('Archived indexed-manifest.yml is exact locally authored index candidate '
            'whose Git blob matches remote readback; no claim of separate raw connector manifest capture.')
    flags = ('exact_connector_readback_equals_submitted_utf8',
             'live_readback_equals_submitted_utf8', 'independent_local_candidate_blob_matches')
    require(set(r) == {'commit', 'blob', 'bytes', 'sha256', 'note', *flags},
            'sota64_focus_index_receipt_fields')
    require(all(r[k] is True for k in flags) and r['note'] == note,
            'sota64_focus_original_readback_claim_or_limit_mismatch')
    require(type(r['bytes']) is int and r['bytes'] == len(snapshot_raw) and
            r['sha256'] == digest(snapshot_raw) and r['blob'] == blob(snapshot_raw),
            'sota64_focus_index_snapshot_mismatch')
    require(isinstance(confirm, dict) and all(confirm.get(k) == v for k, v in {
        'protocol': 'sr3-gate/v1', 'status': 'verified', 'source': source,
        'pdf_sha256': source_sha, 'path': path, 'record_id': record_id,
        'printed_pages': '68', 'pdf_pages': '69'}.items()),
        'sota64_focus_confirm_identity')
    require(isinstance(semantic_raw, bytes) and
            isinstance(confirm.get('commit_sha'), str) and re.fullmatch(r'[0-9a-f]{40}', confirm['commit_sha']) and
            confirm.get('expected_blob_sha') == confirm.get('readback_blob_sha') == blob(semantic_raw) and
            confirm.get('candidate_sha256') == digest(semantic_raw), 'sota64_focus_semantic_bytes_mismatch')
    rec = parse(semantic_raw)
    require(all(rec.get(k) == v for k, v in {'id': record_id, 'source': source,
            'printed_pages': '68', 'pdf_pages': '69', 'content_class': ['rule_exact']}.items()),
            'sota64_focus_semantic_scope_mismatch')
    m = parse(snapshot_raw)
    require(all(m.get(k) == v for k, v in {'id': source, 'source_pdf_sha256': source_sha,
            'catalog_number': 'FanPro25004', 'publisher': 'FanPro', 'edition': 'SR3'}.items()),
            'sota64_focus_manifest_identity')
    require(isinstance(index_pointer, str) and re.fullmatch(r'/verified_semantic_records/(0|[1-9][0-9]*)', index_pointer),
            'sota64_focus_index_pointer')
    entry = ptr(m, index_pointer)
    identity = (record_id, path, confirm['commit_sha'], blob(semantic_raw))
    require(isinstance(entry, dict) and all(entry.get(k) == v for k, v in {
        'id': record_id, 'path': path, 'commit': identity[2], 'blob': identity[3],
        'gate': 'verified', 'content_class': 'rule_exact', 'range_printed': [68, 68],
        'range_pdf': [69, 69]}.items()) and entry.get('contiguous_advance') is False and
        all(type(n) is int for n in entry['range_printed'] + entry['range_pdf']) and
        list(_registrations(m, identity)).count((identity, 'verified')) == 1,
        'sota64_focus_index_registration_mismatch')
    return r['commit'], r['blob'], 'sources/manifests/StateOfTheArt2064.yml', None, 'sota64-focus-candidate-receipt/v1'


def mits_active_procedure_receipt(r, snapshot_raw, confirm, semantic_raw, index_pointer, parent_blob):
    """Bind the three December 1 active-procedure receipts; not custody proof."""
    from validator import parse, ptr, encoded
    from index_transition import _registrations
    source, source_sha = 'source.mits', 'd96829f0393ed61052d7d7b8ab9e355c37156788dd5594ff4bd1e30df6eed427'
    scopes = {
        'rules/magic/astral-projection-loss.yml': ('rule.magic.astral-projection-loss', '31', '32', [31, 31], [32, 32], 'rule_exact'),
        'procedures/magic/talismongering.yml': ('procedure.magic.talismongering', '40-42', '41-43', [40, 42], [41, 43], 'rule_procedure'),
        'procedures/magic/alchemy.yml': ('procedure.magic.alchemy', '40,42', '41,43', [40, 42], [41, 43], 'rule_procedure'),
    }
    require(isinstance(confirm, dict) and confirm.get('path') in scopes, 'mits_active_confirm_scope')
    path = confirm['path']
    rid, printed, pdf, pr, ph, cls = scopes[path]
    extra = 'main_readback_matches' if cls == 'rule_exact' else 'semantic_readback'
    require(set(r) == {'commit', 'blob', 'bytes', 'sha256', 'exact_readback', 'prior_blob', 'global_page_credit', extra}, 'mits_active_receipt_fields')
    require(r['exact_readback'] is True and type(r['global_page_credit']) is int and r['global_page_credit'] == 0, 'mits_active_receipt_status')
    require(isinstance(parent_blob, str) and re.fullmatch(r'[0-9a-f]{40}', parent_blob) and r['prior_blob'] == parent_blob, 'mits_active_parent_pin')
    require(type(r['bytes']) is int and r['bytes'] == len(snapshot_raw) and r['sha256'] == digest(snapshot_raw) and r['blob'] == blob(snapshot_raw), 'mits_active_snapshot')
    require(isinstance(semantic_raw, bytes), 'mits_active_semantic_bytes_required')
    sb = blob(semantic_raw)
    sc = confirm.get('commit_sha')
    require(isinstance(sc, str) and re.fullmatch(r'[0-9a-f]{40}', sc) and all(confirm.get(k) == v for k, v in {'protocol': 'sr3-gate/v1', 'status': 'verified', 'source': source, 'pdf_sha256': source_sha, 'record_id': rid, 'printed_pages': printed, 'pdf_pages': pdf, 'candidate_sha256': digest(semantic_raw), 'expected_blob_sha': sb, 'readback_blob_sha': sb}.items()), 'mits_active_confirm_identity')
    require(isinstance(confirm.get('immutable_sha256'), str) and re.fullmatch(r'[0-9a-f]{64}', confirm['immutable_sha256']), 'mits_active_immutable_digest')
    if cls == 'rule_exact':
        require(r[extra] is True, 'mits_active_semantic_readback')
    else:
        require(encoded(r[extra]) == encoded({'commit': sc, 'blob': sb, 'bytes': len(semantic_raw), 'exact_readback': True}), 'mits_active_semantic_readback')
    rec = parse(semantic_raw)
    require(all(rec.get(k) == v for k, v in {'id': rid, 'source': source, 'printed_pages': printed, 'pdf_pages': pdf, 'edition_scope': 'SR3', 'content_class': [cls]}.items()), 'mits_active_record_identity')
    m = parse(snapshot_raw)
    require(all(m.get(k) == v for k, v in {'id': source, 'catalog_number': 'FASA7907', 'publisher': 'FASA Corporation', 'edition': 'SR3', 'source_pdf_sha256': source_sha}.items()), 'mits_active_manifest_identity')
    require(isinstance(index_pointer, str) and re.fullmatch(r'/verified_source_specific_rule_sections/(0|[1-9][0-9]*)', index_pointer), 'mits_active_index_pointer')
    entry = ptr(m, index_pointer)
    expected = {'record_id': rid, 'path': path, 'commit': sc, 'blob': sb, 'gate': 'verified', 'range_printed': pr, 'range_pdf': ph, 'source_sha256': source_sha, 'candidate_sha256': confirm['candidate_sha256'], 'immutable_sha256': confirm['immutable_sha256'], 'original_image_review': 'complete_for_record', 'global_page_credit': 0}
    require(isinstance(entry, dict) and all(k in entry and encoded(entry[k]) == encoded(v) for k, v in expected.items()) and list(_registrations(m, (rid, path, sc, sb))).count(((rid, path, sc, sb), 'verified')) == 1, 'mits_active_registration')
    return r['commit'], r['blob'], 'sources/manifests/MitS.yml', r['prior_blob'], 'mits-active-procedure-index-receipt/v1'


def mits_p162_idol_receipt(r, snapshot_raw, confirm, semantic_raw, index_pointer):
    """Exact p162 Idol receipt; absent parent digest is not original custody."""
    from validator import parse, ptr, encoded
    from index_transition import _registrations
    source, source_sha = 'source.mits', 'd96829f0393ed61052d7d7b8ab9e355c37156788dd5594ff4bd1e30df6eed427'
    scopes = {f'options/magic/idol-{n}.yml': f'option.magic.idol-{n}' for n in ('sky-father', 'wild-huntsman', 'trickster')}
    require(isinstance(confirm, dict) and confirm.get('path') in scopes, 'mits_idol_confirm_scope')
    path, rid = confirm['path'], scopes[confirm['path']]
    require(set(r) == {'commit', 'blob', 'bytes', 'exact_text_match', 'exact_git_blob_match'}, 'mits_idol_receipt_fields')
    require(r['exact_text_match'] is True and r['exact_git_blob_match'] is True, 'mits_idol_readback_flags')
    require(type(r['bytes']) is int and r['bytes'] == len(snapshot_raw) and r['blob'] == blob(snapshot_raw), 'mits_idol_snapshot')
    require(isinstance(semantic_raw, bytes), 'mits_idol_semantic_bytes_required')
    sb, sc = blob(semantic_raw), confirm.get('commit_sha')
    require(isinstance(sc, str) and re.fullmatch(r'[0-9a-f]{40}', sc) and all(confirm.get(k) == v for k, v in {'protocol': 'sr3-gate/v1', 'status': 'verified', 'source': source, 'pdf_sha256': source_sha, 'record_id': rid, 'printed_pages': '162', 'pdf_pages': '163', 'candidate_sha256': digest(semantic_raw), 'expected_blob_sha': sb, 'readback_blob_sha': sb}.items()), 'mits_idol_confirm_identity')
    require(isinstance(confirm.get('immutable_sha256'), str) and re.fullmatch(r'[0-9a-f]{64}', confirm['immutable_sha256']), 'mits_idol_immutable_digest')
    rec, m = parse(semantic_raw), parse(snapshot_raw)
    require(all(rec.get(k) == v for k, v in {'id': rid, 'source': source, 'printed_pages': '162', 'pdf_pages': '163', 'edition_scope': 'SR3', 'content_class': ['character_option']}.items()), 'mits_idol_record_identity')
    require(all(m.get(k) == v for k, v in {'id': source, 'catalog_number': 'FASA7907', 'publisher': 'FASA Corporation', 'edition': 'SR3', 'source_pdf_sha256': source_sha}.items()), 'mits_idol_manifest_identity')
    require(isinstance(index_pointer, str) and re.fullmatch(r'/verified_source_specific_rule_sections/(0|[1-9][0-9]*)', index_pointer), 'mits_idol_index_pointer')
    entry = ptr(m, index_pointer)
    expected = {'record_id': rid, 'path': path, 'commit': sc, 'blob': sb, 'gate': 'verified', 'range_printed': [162, 162], 'range_pdf': [163, 163], 'source_sha256': source_sha, 'candidate_sha256': confirm['candidate_sha256'], 'immutable_sha256': confirm['immutable_sha256'], 'original_image_review': 'complete_for_record', 'global_page_credit': 0}
    require(isinstance(entry, dict) and all(k in entry and encoded(entry[k]) == encoded(v) for k, v in expected.items()) and list(_registrations(m, (rid, path, sc, sb))).count(((rid, path, sc, sb), 'verified')) == 1, 'mits_idol_registration')
    return r['commit'], r['blob'], 'sources/manifests/MitS.yml', None, 'mits-p162-idol-index-receipt/v1'


def verify_bytes(receipt_raw, snapshot_raw, manifest_path, index_commit,
                 historical_blob, parent_blob=None, *,
                 semantic_commit=None, semantic_blob=None, confirm=None,
                 semantic_raw=None, index_pointer=None):
    """Check exact archived bytes against independently obtained Git blob pins.

    This lower-level diagnostic does not establish Git ancestry or custody.
    Supported schemas include the observed Matrix and Target: Matrix receipt shapes.
    """
    r = json.loads(receipt_raw, object_pairs_hook=pairs)
    require(isinstance(r, dict), 'inline_index_receipt_object_required')
    require(re.fullmatch(r'[0-9a-f]{40}', index_commit) and
            re.fullmatch(r'[0-9a-f]{40}', historical_blob), 'inline_index_full_git_pin_required')
    require(manifest_path == 'sources/manifests/M&M.yml' or
            re.fullmatch(r'sources/manifests/[A-Za-z0-9_.-]+\.yml', manifest_path),
            'inline_index_manifest_path_required')
    if {'commit_sha', 'blob_sha', 'manifest_path', 'readback_exact'} <= r.keys():
        require(set(r) <= {'commit_sha', 'blob_sha', 'manifest_path', 'readback_exact',
                           'prior_blob_sha', 'contiguous_advance'}, 'inline_index_unknown_receipt_fields')
        commit, recorded_blob, path = r['commit_sha'], r['blob_sha'], r['manifest_path']
        require(r['readback_exact'] is True, 'inline_index_original_readback_missing')
        if 'contiguous_advance' in r:
            require(type(r['contiguous_advance']) is bool, 'inline_index_invalid_advance_type')
        prior = r.get('prior_blob_sha')
        schema = 'rigger-index-receipt/v1'
    elif {'commit', 'blob', 'path', 'exact_commit_live_bytes', 'registration_key'} <= r.keys():
        require(set(r) <= {'commit', 'blob', 'path', 'exact_commit_live_bytes', 'registration_key'},
                'inline_index_unknown_receipt_fields')
        commit, recorded_blob, path = r['commit'], r['blob'], r['path']
        require(r['exact_commit_live_bytes'] is True, 'inline_index_original_readback_missing')
        require(isinstance(r['registration_key'], str) and r['registration_key'],
                'inline_index_registration_key_required')
        prior = None
        schema = 'split-index-receipt/v1'
    elif 'exact_commit_and_branch_readback' in r:
        required = {'path', 'commit', 'blob', 'previous_blob', 'semantic_commit',
                    'semantic_blob', 'exact_commit_and_branch_readback', 'commit_sha', 'blob_sha'}
        require(set(r) == required, 'inline_index_matrix_receipt_fields')
        require(manifest_path in ('sources/manifests/Matrix.yml',
                                  'sources/manifests/TargetMatrix.yml'),
                'inline_index_matrix_manifest_required')
        commit, recorded_blob, path = r['commit'], r['blob'], r['path']
        require((r['commit_sha'], r['blob_sha']) == (commit, recorded_blob),
                'inline_index_matrix_conflicting_aliases')
        require(r['exact_commit_and_branch_readback'] is True,
                'inline_index_original_readback_missing')
        require(all(isinstance(x, str) and re.fullmatch(r'[0-9a-f]{40}', x)
                    for x in (semantic_commit, semantic_blob, parent_blob)),
                'inline_index_matrix_external_pins_required')
        require((r['semantic_commit'], r['semantic_blob']) == (semantic_commit, semantic_blob),
                'inline_index_matrix_semantic_identity_mismatch')
        prior = r['previous_blob']
        require(isinstance(prior, str) and prior == parent_blob,
                'inline_index_parent_blob_mismatch')
        schema = 'matrix-index-receipt/v1'
        if manifest_path == 'sources/manifests/TargetMatrix.yml':
            require(isinstance(confirm, dict) and confirm.get('protocol') == 'sr3-gate/v1'
                    and confirm.get('status') == 'verified',
                    'inline_index_target_matrix_verified_confirm_required')
            require(confirm.get('source') == 'source.fasa-7219' and
                    confirm.get('pdf_sha256') == 'dc9fbba78b9eb5efc60941213a90dfa0be190275dc92ea671631ddb7db154c4b',
                    'inline_index_target_matrix_original_identity_mismatch')
            require(isinstance(confirm.get('record_id'), str) and confirm['record_id'].strip()
                    and isinstance(confirm.get('path'), str)
                    and re.fullmatch(r'(references|rule|rules|equipment|options|entities|world|procedure|procedures)/[\w./-]+\.yml', confirm['path'])
                    and '..' not in confirm['path'].split('/'),
                    'inline_index_target_matrix_record_identity_required')
            require(confirm.get('commit_sha') == semantic_commit and
                    confirm.get('readback_blob_sha') == semantic_blob and
                    confirm.get('expected_blob_sha') == semantic_blob,
                    'inline_index_target_matrix_semantic_identity_mismatch')
            schema = 'target-matrix-index-receipt/v1'
    elif (manifest_path == 'sources/manifests/SprawlSurvivalGuide.yml' or
          (manifest_path == 'sources/manifests/TargetWastelands.yml' and 'index_commit_sha' in r)):
        if manifest_path == 'sources/manifests/SprawlSurvivalGuide.yml':
            source, pdf_sha, record_id, record_path, schema = (
                'source.fanpro-10667', 'b0855865c06b20f8c71251d45d980d54470990af656277f5b9ace9264a9e309f',
                'rule.lifestyle.ssg-detailed-lifestyle-edges-flaws-p137-144',
                'rules/lifestyle/ssg-detailed-lifestyle-edges-flaws-p137-144.yml',
                'ssg-lifestyle-p137-index-receipt/v1')
            label = 'ssg'
        else:
            source, pdf_sha, record_id, record_path, schema = (
                'source.fanpro-10653', '31db497dcbe649eda35b596ed2dff9475241518027137c65f35ea720b03d0c6b',
                'catalog.gear.target-wastelands-underwater-systems',
                'entities/gear/target-wastelands-underwater-systems.yml',
                'wastelands-underwater-p131-index-receipt/v1')
            label = 'wastelands_underwater'
        required = {'path', 'prior_blob_sha', 'index_commit_sha', 'index_blob_sha',
                    'record_id', 'semantic_commit_sha', 'semantic_blob_sha',
                    'candidate_sha256', 'immutable_sha256', 'committed_exact',
                    'live_exact', 'semantic_committed_exact', 'semantic_live_exact', 'status'}
        require(set(r) == required, f'inline_index_{label}_receipt_fields')
        require(isinstance(confirm, dict) and confirm.get('protocol') == 'sr3-gate/v1'
                and confirm.get('status') == 'verified', f'inline_index_{label}_verified_confirm_required')
        require(confirm.get('source') == source and confirm.get('pdf_sha256') == pdf_sha,
                f'inline_index_{label}_original_identity_mismatch')
        require(r['record_id'] == record_id and r['record_id'] == confirm.get('record_id') and
                confirm.get('path') == record_path,
                f'inline_index_{label}_record_identity_mismatch')
        require(r['status'] == 'indexed' and all(r[k] is True for k in (
                    'committed_exact', 'live_exact', 'semantic_committed_exact', 'semantic_live_exact')),
                'inline_index_original_readback_missing')
        require(all(isinstance(x, str) and re.fullmatch(r'[0-9a-f]{40}', x)
                    for x in (r['semantic_commit_sha'], r['semantic_blob_sha'], parent_blob)),
                f'inline_index_{label}_external_pins_required')
        require(r['semantic_commit_sha'] == confirm.get('commit_sha') and
                r['semantic_blob_sha'] == confirm.get('expected_blob_sha') == confirm.get('readback_blob_sha'),
                f'inline_index_{label}_semantic_identity_mismatch')
        require(all(isinstance(r[k], str) and re.fullmatch(r'[0-9a-f]{64}', r[k])
                    and r[k] == confirm.get(k) for k in ('candidate_sha256', 'immutable_sha256')),
                f'inline_index_{label}_digest_mismatch')
        commit, recorded_blob, path = r['index_commit_sha'], r['index_blob_sha'], r['path']
        prior = r['prior_blob_sha']
        require(prior == parent_blob, 'inline_index_parent_blob_mismatch')
    elif manifest_path == 'sources/manifests/TargetWastelands.yml':
        required = {'source', 'record_id', 'index_commit', 'manifest_blob_sha',
                    'previous_manifest_blob_sha', 'readback_commit_and_main_blob_match',
                    'semantic_commit'}
        require(set(r) == required, 'inline_index_wastelands_receipt_fields')
        require(isinstance(confirm, dict) and confirm.get('protocol') == 'sr3-gate/v1'
                and confirm.get('status') == 'verified', 'inline_index_wastelands_verified_confirm_required')
        require(r['source'] == confirm.get('source') == 'source.fanpro-10653'
                and confirm.get('pdf_sha256') == '31db497dcbe649eda35b596ed2dff9475241518027137c65f35ea720b03d0c6b',
                'inline_index_wastelands_original_identity_mismatch')
        require(isinstance(r['record_id'], str) and bool(r['record_id'])
                and r['record_id'] == confirm.get('record_id'),
                'inline_index_wastelands_record_identity_mismatch')
        require(all(isinstance(x, str) and re.fullmatch(r'[0-9a-f]{40}', x)
                    for x in (confirm.get('commit_sha'), confirm.get('readback_blob_sha'), parent_blob)),
                'inline_index_wastelands_external_pins_required')
        require(r['semantic_commit'] == confirm['commit_sha']
                and confirm.get('expected_blob_sha') == confirm['readback_blob_sha'],
                'inline_index_wastelands_semantic_identity_mismatch')
        require(r['readback_commit_and_main_blob_match'] is True,
                'inline_index_original_readback_missing')
        commit, recorded_blob, path = r['index_commit'], r['manifest_blob_sha'], manifest_path
        prior = r['previous_manifest_blob_sha']
        require(prior == parent_blob, 'inline_index_parent_blob_mismatch')
        schema = 'wastelands-alter-pressure-index-receipt/v1'
    elif manifest_path == 'sources/manifests/SRComp.yml' and 'registration_delta' in r:
        # Original p17 custom-trait archive. Only this observed record/format
        # is supported; the receipt contains no historical parent blob pin.
        required = {'path', 'commit', 'blob', 'record_id',
                    'exact_commit_and_live_readback', 'registration_delta'}
        require(set(r) == required, 'inline_index_srcomp_p17_receipt_fields')
        require(r['exact_commit_and_live_readback'] is True,
                'inline_index_original_readback_missing')
        require(type(r['registration_delta']) is int and r['registration_delta'] == 1,
                'inline_index_srcomp_p17_registration_delta')
        require(isinstance(confirm, dict) and confirm.get('protocol') == 'sr3-gate/v1'
                and confirm.get('status') == 'verified',
                'inline_index_srcomp_p17_verified_confirm_required')
        source_sha = '8c52409108459a130ff6292722d98dc1f7a65cf870e63e363c34dc1dc299afd5'
        record_id = 'option.character-creation.srcomp-custom-edge-flaw-worked-example-p17'
        record_path = 'options/character-creation/srcomp-custom-edge-flaw-worked-example-p17.yml'
        require(confirm.get('source') == 'source.srcomp' and confirm.get('pdf_sha256') == source_sha
                and confirm.get('printed_pages') == '17' and confirm.get('pdf_pages') == '18',
                'inline_index_srcomp_p17_original_identity_mismatch')
        require(r['record_id'] == confirm.get('record_id') == record_id
                and confirm.get('path') == record_path,
                'inline_index_srcomp_p17_record_identity_mismatch')
        require(all(isinstance(confirm.get(k), str) and re.fullmatch(r'[0-9a-f]{40}', confirm[k])
                    for k in ('commit_sha', 'readback_blob_sha'))
                and confirm.get('expected_blob_sha') == confirm.get('readback_blob_sha'),
                'inline_index_srcomp_p17_semantic_identity_mismatch')
        require(all(isinstance(confirm.get(k), str) and re.fullmatch(r'[0-9a-f]{64}', confirm[k])
                    for k in ('candidate_sha256', 'immutable_sha256')),
                'inline_index_srcomp_p17_digest_required')
        from validator import parse
        manifest = parse(snapshot_raw)
        require(isinstance(manifest, dict) and manifest.get('id') == confirm['source']
                and manifest.get('catalog_number') == 'FASA7905a'
                and manifest.get('edition') == 'SR3'
                and manifest.get('publisher') == 'FASA Corporation'
                and manifest.get('source_pdf_sha256') == source_sha,
                'inline_index_srcomp_p17_snapshot_identity_mismatch')
        section = manifest.get('postcompletion_mechanics_recovery')
        regs = section.get('verified_semantic_records') if isinstance(section, dict) else None
        require(isinstance(regs, list), 'inline_index_srcomp_p17_registrations_required')
        matches = [e for e in regs if isinstance(e, dict) and
                   (e.get('id') == record_id or e.get('path') == record_path)]
        require(len(matches) == 1, 'inline_index_srcomp_p17_unique_registration_required')
        entry = matches[0]
        from index_transition import _identity, _gate
        require(_identity(entry) == (record_id, record_path, confirm['commit_sha'],
                                     confirm['readback_blob_sha'])
                and _gate(entry) == 'verified'
                and entry.get('content_class') == 'character_option'
                and entry.get('original_source_sha256') == source_sha
                and entry.get('range_printed') == [17, 17]
                and entry.get('range_pdf') == [18, 18]
                and all(type(n) is int for n in entry['range_printed'] + entry['range_pdf'])
                and entry.get('contiguous_advance') is False
                and all(entry.get(k) == confirm[k] for k in ('candidate_sha256', 'immutable_sha256')),
                'inline_index_srcomp_p17_registration_mismatch')
        commit, recorded_blob, path = r['commit'], r['blob'], r['path']
        prior, schema = None, 'srcomp-p17-index-receipt/v1'
    elif manifest_path == 'sources/manifests/SRComp.yml':
        from srcomp_index_receipts import adapt
        commit, recorded_blob, path, prior, schema = adapt(r, snapshot_raw, manifest_path, confirm)
    elif manifest_path == 'sources/manifests/MrJohnsonsLittleBlackBook.yml':
        # Actual FanPro25003 archived compact index receipt. The exact flag
        # attests the retained snapshot only; do not invent an original parent
        # digest or distinguish branch/commit attestations absent in the receipt.
        # Full verify() still requires original artifact custody, exact historical
        # bytes and the separate actual Git registration transition.
        require(set(r) == {'commit', 'blob', 'exact'},
                'inline_index_mjlbb_receipt_fields')
        require(r['exact'] is True, 'inline_index_original_readback_missing')
        require(isinstance(confirm, dict) and confirm.get('protocol') == 'sr3-gate/v1'
                and confirm.get('status') == 'verified',
                'inline_index_mjlbb_verified_confirm_required')
        source_sha = '2426699e60652473e1d1be3387c6baf45fa950d3b1ae05e8cfd07302bc34cd5d'
        require(confirm.get('source') == 'source.fanpro-25003' and
                confirm.get('pdf_sha256') == source_sha,
                'inline_index_mjlbb_original_identity_mismatch')
        record_id, record_path = confirm.get('record_id'), confirm.get('path')
        require(isinstance(record_id, str) and record_id.startswith('reference.mjlbb.')
                and isinstance(record_path, str)
                and re.fullmatch(r'references/campaign/mjlbb-[A-Za-z0-9_-]+\.yml', record_path),
                'inline_index_mjlbb_record_identity_required')
        require(all(isinstance(confirm.get(k), str) and
                    re.fullmatch(r'[0-9a-f]{40}', confirm[k]) for k in
                    ('commit_sha', 'readback_blob_sha')) and
                confirm.get('expected_blob_sha') == confirm.get('readback_blob_sha'),
                'inline_index_mjlbb_semantic_identity_mismatch')
        require(all(isinstance(confirm.get(k), str) and
                    re.fullmatch(r'[0-9a-f]{64}', confirm[k]) for k in
                    ('candidate_sha256', 'immutable_sha256')),
                'inline_index_mjlbb_digest_required')
        # Reuse the strict YAML parser rather than accepting duplicate keys.
        from validator import parse
        manifest = parse(snapshot_raw)
        require(isinstance(manifest, dict) and manifest.get('id') == confirm['source']
                and manifest.get('catalog_number') == 'FanPro25003'
                and manifest.get('edition') == 'SR3'
                and manifest.get('source_pdf_sha256') == source_sha,
                'inline_index_mjlbb_snapshot_identity_mismatch')
        regs = manifest.get('verified_semantic_records')
        require(isinstance(regs, list), 'inline_index_mjlbb_registrations_required')
        matches = [e for e in regs if isinstance(e, dict) and
                   (e.get('id') == record_id or e.get('path') == record_path)]
        require(len(matches) == 1, 'inline_index_mjlbb_unique_registration_required')
        entry = matches[0]
        require(entry.get('id') == record_id and entry.get('path') == record_path
                and entry.get('commit') == confirm['commit_sha']
                and entry.get('blob') == confirm['readback_blob_sha']
                and entry.get('gate') == 'verified'
                and all(entry.get(k) == confirm[k] for k in
                        ('candidate_sha256', 'immutable_sha256')),
                'inline_index_mjlbb_registration_mismatch')
        commit, recorded_blob, path = r['commit'], r['blob'], manifest_path
        prior, schema = None, 'mjlbb-compact-index-receipt/v1'
    elif manifest_path == 'sources/manifests/Rigger3Revised.yml' and 'previous_manifest_blob' in r and 'verified_semantic_records' not in r:
        # Original compact receipt shape observed in five source-local transactions.
        required = {'index_commit', 'manifest_blob', 'live_blob', 'previous_manifest_blob',
                    'semantic_commit', 'semantic_blob', 'historical_and_live_readbacks_match'}
        require(set(r) == required, 'inline_index_r3r_compact_fields')
        require(r['historical_and_live_readbacks_match'] is True and
                r['live_blob'] == r['manifest_blob'], 'inline_index_original_readback_missing')
        from r3r_mm_index_receipts import R3R_SOURCE, R3R_SHA
        from index_transition import _identity, _gate, _registrations
        from validator import parse
        records = {
            'rules/vehicles/r3-revised-andrews-game-backlash-p88.yml':
                ('rule.vehicles.r3-revised-andrews-game-backlash-p88', [88, 88], [90, 90], 'rule_exact'),
            'rules/gear/r3-revised-other-toys-installation-prerequisites-p100.yml':
                ('rule.gear.r3-revised-other-toys-installation-prerequisites-p100', [100, 100], [102, 102], 'rule_exact'),
            'equipment/gear/r3-revised-new-toys-weight-dashes-p98-101.yml':
                ('equipment.gear.r3-revised-new-toys-weight-dashes-p98-101', [98, 101], [100, 103], 'equipment_stat'),
            'rules/vehicles/r3-revised-intermediate-design-examples-p111.yml':
                ('rule.vehicles.r3-revised-intermediate-design-examples-p111', [111, 111], [113, 113], 'rule_exact'),
            'equipment/gear/r3-revised-new-toys-p90-market-dashes.yml':
                ('equipment.gear.r3-revised-new-toys-p90-market-dashes', [90, 90], [92, 92], 'equipment_stat'),
            'equipment/gear/r3-revised-new-toys-p90-lower-table-dashes.yml':
                ('equipment.gear.r3-revised-new-toys-p90-lower-table-dashes', [90, 90], [92, 92], 'equipment_stat'),
        }
        require(isinstance(confirm, dict) and confirm.get('protocol') == 'sr3-gate/v1' and
                confirm.get('status') == 'verified' and confirm.get('source') == R3R_SOURCE and
                confirm.get('pdf_sha256') == R3R_SHA, 'inline_index_r3r_compact_confirm')
        record_path = confirm.get('path')
        require(isinstance(record_path, str) and record_path in records, 'inline_index_r3r_compact_path')
        record_id, printed, pdf, content_class = records[record_path]
        def folios(span):
            return str(span[0]) if span[0] == span[1] else f'{span[0]}-{span[1]}'
        require(confirm.get('record_id') == record_id and confirm.get('printed_pages') == folios(printed) and
                confirm.get('pdf_pages') == folios(pdf), 'inline_index_r3r_compact_record_scope')
        require(all(isinstance(x, str) and re.fullmatch(r'[0-9a-f]{40}', x) for x in
                    (r['semantic_commit'], r['semantic_blob'], parent_blob)), 'inline_index_r3r_compact_pins')
        require(r['semantic_commit'] == confirm.get('commit_sha') and
                r['semantic_blob'] == confirm.get('expected_blob_sha') == confirm.get('readback_blob_sha'),
                'inline_index_r3r_compact_semantic')
        prior = r['previous_manifest_blob']
        require(prior == parent_blob, 'inline_index_parent_blob_mismatch')
        doc = parse(snapshot_raw)
        require(isinstance(doc, dict) and (doc.get('id'), doc.get('source_pdf_sha256'), doc.get('catalog_number'),
                doc.get('edition'), doc.get('publisher')) == (R3R_SOURCE, R3R_SHA, 'FanPro10662',
                'Shadowrun Third Edition', 'FanPro'), 'inline_index_r3r_compact_source')
        regs = doc.get('verified_semantic_records')
        require(isinstance(regs, list), 'inline_index_r3r_compact_registrations')
        matches = [e for e in regs if isinstance(e, dict) and (e.get('id') == record_id or e.get('path') == record_path)]
        identity = (record_id, record_path, r['semantic_commit'], r['semantic_blob'])
        require(len(matches) == 1 and _identity(matches[0]) == identity and _gate(matches[0]) == 'verified' and
                list(_registrations(doc, identity)).count((identity, 'verified')) == 1,
                'inline_index_r3r_compact_registration')
        entry = matches[0]
        require(entry.get('range_printed') == printed and entry.get('range_pdf') == pdf and
                all(type(n) is int for n in entry['range_printed'] + entry['range_pdf']) and
                entry.get('content_class') == content_class and entry.get('original_source_sha256') == R3R_SHA and
                entry.get('contiguous_advance') is False, 'inline_index_r3r_compact_registration_scope')
        require(all(isinstance(entry.get(k), str) and re.fullmatch(r'[0-9a-f]{64}', entry[k])
                    for k in ('baseline_sha256', 'candidate_sha256', 'immutable_sha256')) and
                all(entry[k] == confirm.get(k) for k in ('candidate_sha256', 'immutable_sha256')),
                'inline_index_r3r_compact_registration_digest')
        commit, recorded_blob, path = r['index_commit'], r['manifest_blob'], manifest_path
        schema = 'r3r-compact-parent-index-receipt/v1'
    elif manifest_path == 'sources/manifests/Rigger3Revised.yml' and 'verified_semantic_records' in r:
        # These four original receipts contain a count, not a parent/semantic pin.
        # Confirm, actual Git transition and independent custody remain mandatory.
        from r3r_mm_index_receipts import R3R_SOURCE, R3R_SHA
        from index_transition import _identity, _gate, _registrations
        from validator import parse
        required = {'commit_sha', 'blob_sha', 'exact_commit_and_live_readback', 'verified_semantic_records'}
        has_parent = 'previous_manifest_blob' in r
        require(set(r) == (required | {'previous_manifest_blob'} if has_parent else required), 'inline_index_r3r_count_fields')
        require(r['exact_commit_and_live_readback'] is True, 'inline_index_original_readback_missing')
        records = {
            'rules/drones/r3-revised-snake-eyes-sensory-qualifications-p93-94.yml':
                ('rule.drones.r3-revised-snake-eyes-sensory-qualifications-p93-94', [93, 94], [95, 96], 'rule_exact'),
            'rules/gear/r3-revised-remote-control-accessory-ports-p95.yml':
                ('rule.gear.r3-revised-remote-control-accessory-ports-p95', [95, 95], [97, 97], 'rule_exact'),
            'equipment/gear/r3-revised-snake-eyes-full-x-market-dashes-p95.yml':
                ('equipment.gear.r3-revised-snake-eyes-full-x-market-dashes-p95', [95, 95], [97, 97], 'equipment_stat'),
            'rules/gear/r3-revised-scre-game-eligibility-p94.yml':
                ('rule.gear.r3-revised-scre-game-eligibility-p94', [94, 94], [96, 96], 'rule_exact'),
        }
        require(isinstance(confirm, dict) and confirm.get('protocol') == 'sr3-gate/v1' and
                confirm.get('status') == 'verified' and confirm.get('source') == R3R_SOURCE and
                confirm.get('pdf_sha256') == R3R_SHA, 'inline_index_r3r_count_confirm')
        record_path = confirm.get('path')
        parent_records = {
            'rules/vehicles/r3-revised-mechanic-scheduling-p124.yml':
                ('rule.vehicles.r3-revised-mechanic-scheduling-p124', [124, 124], [126, 126], 'rule_exact'),
            'rules/drones/r3-revised-autosoft-chip-loading-p44-99-142.yml':
                ('rule.drones.r3-revised-autosoft-chip-loading-p44-99-142', [99, 99], [101, 101], 'rule_exact'),
            'rules/vehicles/r3-revised-modification-example-capacity-p112.yml':
                ('rule.vehicles.r3-revised-modification-example-capacity-p112', [112, 112], [114, 114], 'rule_exact'),
        }
        if has_parent:
            require(isinstance(parent_blob, str) and re.fullmatch(r'[0-9a-f]{40}', parent_blob) and
                    r['previous_manifest_blob'] == parent_blob, 'inline_index_parent_blob_mismatch')
            records = parent_records
        require(isinstance(record_path, str) and record_path in records, 'inline_index_r3r_count_path')
        record_id, printed, pdf, content_class = records[record_path]
        def folios(span):
            return str(span[0]) if span[0] == span[1] else f'{span[0]}-{span[1]}'
        require(confirm.get('record_id') == record_id and confirm.get('printed_pages') == folios(printed) and
                confirm.get('pdf_pages') == folios(pdf), 'inline_index_r3r_count_record_scope')
        require(all(isinstance(confirm.get(k), str) and re.fullmatch(r'[0-9a-f]{40}', confirm[k])
                    for k in ('commit_sha', 'expected_blob_sha', 'readback_blob_sha')) and
                confirm['expected_blob_sha'] == confirm['readback_blob_sha'], 'inline_index_r3r_count_semantic')
        doc = parse(snapshot_raw)
        require(isinstance(doc, dict) and (doc.get('id'), doc.get('source_pdf_sha256'), doc.get('catalog_number'),
                doc.get('edition'), doc.get('publisher')) == (R3R_SOURCE, R3R_SHA, 'FanPro10662',
                'Shadowrun Third Edition', 'FanPro'), 'inline_index_r3r_count_source')
        regs = doc.get('verified_semantic_records')
        require(isinstance(regs, list) and type(r['verified_semantic_records']) is int and
                r['verified_semantic_records'] == len(regs), 'inline_index_r3r_count_registration_count')
        matches = [e for e in regs if isinstance(e, dict) and (e.get('id') == record_id or e.get('path') == record_path)]
        identity = (record_id, record_path, confirm['commit_sha'], confirm['readback_blob_sha'])
        require(len(matches) == 1 and _identity(matches[0]) == identity and _gate(matches[0]) == 'verified' and
                list(_registrations(doc, identity)).count((identity, 'verified')) == 1,
                'inline_index_r3r_count_registration')
        entry = matches[0]
        require(entry.get('range_printed') == printed and entry.get('range_pdf') == pdf and
                all(type(n) is int for n in entry['range_printed'] + entry['range_pdf']) and
                entry.get('content_class') == content_class and entry.get('original_source_sha256') == R3R_SHA and
                entry.get('contiguous_advance') is False, 'inline_index_r3r_count_registration_scope')
        require(all(isinstance(entry.get(k), str) and re.fullmatch(r'[0-9a-f]{64}', entry[k])
                    for k in ('baseline_sha256', 'candidate_sha256', 'immutable_sha256')) and
                all(entry[k] == confirm.get(k) for k in ('candidate_sha256', 'immutable_sha256')),
                'inline_index_r3r_count_registration_digest')
        commit, recorded_blob, path = r['commit_sha'], r['blob_sha'], manifest_path
        prior = r['previous_manifest_blob'] if has_parent else None
        schema = 'r3r-compact-count-parent-index-receipt/v1' if has_parent else 'r3r-compact-count-index-receipt/v1'
    elif manifest_path == 'sources/manifests/Rigger3Revised.yml' and 'exact_proposal_blob_match' in r:
        commit, recorded_blob, path, prior, schema = optempo_receipt(
            r, snapshot_raw, confirm, parent_blob, semantic_commit, semantic_blob)
    elif (manifest_path == 'sources/manifests/Rigger3Revised.yml' or
          (manifest_path == 'sources/manifests/M&M.yml' and 'semantic_live_and_commit_exact' in r)):
        from r3r_mm_index_receipts import adapt
        commit, recorded_blob, path, prior, schema = adapt(r, snapshot_raw, manifest_path, confirm, parent_blob)
    elif (manifest_path == 'sources/manifests/StateOfTheArt2063.yml' and
          isinstance(confirm, dict) and confirm.get('path') ==
          'equipment/sota63-mercenary-field-gear-p73-75.yml'):
        from sota63_field_gear_index_receipt import adapt
        from validator import parse
        commit, recorded_blob, path, prior, schema = adapt(
            r, snapshot_raw, manifest_path, confirm, parent_blob, parse)
    elif manifest_path == 'sources/manifests/StateOfTheArt2063.yml':
        from sota63_example_index_receipts import adapt
        from validator import parse
        commit, recorded_blob, path, prior, schema = adapt(
            r, snapshot_raw, manifest_path, confirm, parent_blob, parse)
    elif manifest_path == 'sources/manifests/MitS.yml' and 'exact_text_match' in r:
        commit, recorded_blob, path, prior, schema = mits_p162_idol_receipt(
            r, snapshot_raw, confirm, semantic_raw, index_pointer)
    elif manifest_path == 'sources/manifests/MitS.yml' and 'exact_readback' in r:
        commit, recorded_blob, path, prior, schema = mits_active_procedure_receipt(
            r, snapshot_raw, confirm, semantic_raw, index_pointer, parent_blob)
    elif manifest_path == 'sources/manifests/StateOfTheArt2064.yml' and 'exact_connector_readback_equals_submitted_utf8' in r:
        commit, recorded_blob, path, prior, schema = sota64_focus_candidate_receipt(
            r, snapshot_raw, confirm, semantic_raw, index_pointer)
    elif manifest_path == 'sources/manifests/StateOfTheArt2064.yml' and (
            'live_and_committed_readbacks_equal' in r or 'index_commit_sha' in r or
            'committed_readback_exact' in r or 'registration_index_zero_based' in r):
        from sota64_index_receipts import adapt
        from validator import parse
        commit, recorded_blob, path, prior, schema = adapt(
            r, snapshot_raw, manifest_path, confirm, parse=parse,
            semantic_raw=semantic_raw, index_pointer=index_pointer)
    elif manifest_path in ('sources/manifests/M&M.yml', 'sources/manifests/CannonCompanion.yml'):
        from source_index_receipts import adapt
        commit, recorded_blob, path, prior, schema = adapt(
            r, snapshot_raw, manifest_path, confirm, parent_blob)
    else:
        raise ValueError('inline_index_unsupported_receipt_schema')
    require((commit, recorded_blob, path) == (index_commit, historical_blob, manifest_path),
            'inline_index_receipt_identity_mismatch')
    require(blob(snapshot_raw) == historical_blob, 'inline_index_snapshot_blob_mismatch')
    if prior is not None:
        require(isinstance(prior, str) and re.fullmatch(r'[0-9a-f]{40}', prior),
                'inline_index_invalid_parent_blob')
        if parent_blob is not None:
            require(prior == parent_blob, 'inline_index_parent_blob_mismatch')
    return {'status': 'consistent_original_index_artifacts', 'schema': schema,
            'index_commit': index_commit, 'index_blob': historical_blob,
            'receipt_sha256': digest(receipt_raw), 'snapshot_sha256': digest(snapshot_raw),
            'receipt_prior_blob': prior, 'receipt_prior_blob_checked': prior is not None and parent_blob is not None,
            'formal_acceptance': False}


def verify(git, manifest_path, transaction, transition):
    """Production CLI supplement to the actual index-transition proof."""
    for key in ('historical_index_receipt_artifact', 'historical_index_snapshot_artifact'):
        require(key in transaction, 'inline_index_missing:' + key)
    receipt = artifact(transaction['historical_index_receipt_artifact'])
    snapshot = artifact(transaction['historical_index_snapshot_artifact'])
    commit = transaction['index_commit']
    require(transition['index_commit'] == commit and
            transition['status'] == 'new_or_changed_verified_registration',
            'inline_index_transition_required')
    actual = git.read(manifest_path, commit)
    require(snapshot == actual, 'inline_index_snapshot_bytes_mismatch')
    r = json.loads(receipt, object_pairs_hook=pairs)
    if manifest_path == 'sources/manifests/TargetWastelands.yml':
        from tw_legacy_index_receipts import applies, verify_original
        if applies(manifest_path, transaction.get('confirm')):
            from validator import parse
            return verify_original(git, receipt, snapshot, transaction, transition, parse)
    if manifest_path == 'sources/manifests/Rigger3Revised.yml':
        from r3r_worksheet_literal_receipt import ID as literal_id, verify as verify_literals
        if r.get('record_id') == literal_id:
            from validator import parse
            return verify_literals(git, r, receipt, snapshot, transaction, transition, parse)
        from r3r_vehicle_threshold_receipt import ID as threshold_id, verify as verify_threshold
        if r.get('record_id') == threshold_id:
            from validator import parse
            return verify_threshold(git, r, receipt, snapshot, transaction, transition, parse)
    if manifest_path == 'sources/manifests/Rigger3Revised.yml' and 'index_commit_and_live_bytes_match' in r:
        from r3r_maintenance_receipt import verify as verify_maintenance
        from validator import parse
        return verify_maintenance(git, r, receipt, snapshot, transaction, transition, parse)
    if manifest_path == 'sources/manifests/Rigger3Revised.yml':
        from r3r_recent_index_receipts import is_recent, verify_artifact_bundle
        if is_recent(r):
            from validator import parse
            return verify_artifact_bundle(r, receipt, snapshot, manifest_path, transaction, transition,
                                          git.read(manifest_path, transition['index_parent']),
                                          parse=parse, artifact=artifact)
    if manifest_path == 'sources/manifests/MitS.yml':
        from mits_ally_index_receipt import applies as ally_applies, verify as verify_ally
        if ally_applies(manifest_path, r, transaction.get('confirm')):
            return verify_ally(git, r, snapshot, transaction, transition)
        from mits_magician_continuation_receipt import applies as magician_applies, verify as verify_magician
        if magician_applies(manifest_path, r, transaction.get('confirm')):
            return verify_magician(git, r, snapshot, transaction, transition)
    if manifest_path == 'sources/manifests/MitS.yml' and 'exact_text_match' in r:
        confirm = transaction['confirm']
        require(confirm.get('path') in ('options/magic/idol-sky-father.yml', 'options/magic/idol-wild-huntsman.yml', 'options/magic/idol-trickster.yml'), 'mits_idol_confirm_scope')
        result = verify_bytes(receipt, snapshot, manifest_path, commit, blob(actual),
                              confirm=confirm, semantic_raw=git.read(confirm['path'], confirm['commit_sha']),
                              index_pointer=transition['index_pointer'])
        result['independent_custody_attested_by_adapter'] = False
        return result
    if manifest_path == 'sources/manifests/MitS.yml' and 'exact_readback' in r:
        confirm = transaction['confirm']
        require(confirm.get('path') in ('rules/magic/astral-projection-loss.yml', 'procedures/magic/talismongering.yml', 'procedures/magic/alchemy.yml'), 'mits_active_confirm_scope')
        result = verify_bytes(receipt, snapshot, manifest_path, commit, blob(actual),
                              blob(git.read(manifest_path, transition['index_parent'])),
                              confirm=confirm, semantic_raw=git.read(confirm['path'], confirm['commit_sha']),
                              index_pointer=transition['index_pointer'])
        result['independent_custody_attested_by_adapter'] = False
        return result
    if manifest_path == 'sources/manifests/StateOfTheArt2063.yml':
        from sota63_nov30_readbacks import applies as nov30_applies, verify as verify_nov30
        if nov30_applies(manifest_path, r, transaction.get('confirm')):
            from validator import parse, ptr
            return verify_nov30(git, r, receipt, snapshot, transaction, transition, parse, ptr)
        from sota63_replacement_readbacks import applies, verify as verify_replacement
        if applies(manifest_path, r, transaction.get('confirm')):
            from validator import parse, ptr
            return verify_replacement(git, r, receipt, snapshot, transaction, transition, parse, ptr)
    if manifest_path == 'sources/manifests/StateOfTheArt2064.yml':
        from sota64_communications_receipt import PATH as communications_path, verify as verify_communications
        if transaction.get('confirm', {}).get('path') == communications_path:
            from validator import parse, ptr
            return verify_communications(git, r, receipt, snapshot, transaction, transition, parse, ptr)
        from sota64_legacy_index_receipts import applies as legacy_applies, verify as verify_legacy
        if legacy_applies(transaction.get('confirm')):
            from validator import parse, ptr
            return verify_legacy(git, receipt, snapshot, transaction, transition, parse, ptr)
        from sota64_dossier_receipt import applies as dossier_applies, verify as verify_dossier
        if dossier_applies(transaction.get('confirm')):
            from validator import parse, ptr
            return verify_dossier(git, r, receipt, snapshot, transaction, transition, parse, ptr)
        from sota64_correction_receipts import SCOPES, verify as verify_correction
        if transaction.get('confirm', {}).get('path') in SCOPES:
            from validator import parse, ptr
            return verify_correction(git, r, receipt, snapshot, transaction, transition, parse, ptr)
    if manifest_path == 'sources/manifests/StateOfTheArt2064.yml' and 'exact_connector_readback_equals_submitted_utf8' in r:
        confirm = transaction['confirm']
        require(confirm.get('path') == 'rules/magic/sota64-adept-foci-p68.yml', 'sota64_focus_record_path_mismatch')
        result = verify_bytes(receipt, snapshot, manifest_path, commit, blob(actual),
                              confirm=confirm, semantic_raw=git.read(confirm['path'], confirm['commit_sha']),
                              index_pointer=transition['index_pointer'])
        result['separate_raw_connector_manifest_capture_archived'] = False
        result['independent_custody_attested_by_adapter'] = False
        return result
    if manifest_path == 'sources/manifests/StateOfTheArt2064.yml' and 'registration_index_zero_based' in r:
        from sota64_index_receipts import SENSORS
        confirm = transaction['confirm']
        require(confirm.get('path') == SENSORS, 'sota64_armor_record_path_mismatch')
        return verify_bytes(receipt, snapshot, manifest_path, commit, blob(actual),
                            confirm=confirm, semantic_raw=git.read(SENSORS, confirm['commit_sha']),
                            index_pointer=transition['index_pointer'])
    prior = None
    if ('prior_blob_sha' in r or 'exact_commit_and_branch_readback' in r or
            (manifest_path == 'sources/manifests/CannonCompanion.yml' and
             ('prior_blob' in r or ('index' in r and transaction.get('confirm', {}).get('path') ==
                                    'rules/combat/cannon-companion-small-unit-tactics-last-action-p105-106.yml'))) or
            manifest_path == 'sources/manifests/TargetWastelands.yml' or
            manifest_path == 'sources/manifests/StateOfTheArt2063.yml' or
            (manifest_path == 'sources/manifests/Rigger3Revised.yml' and
             ('source_manifest_before_blob' in r or 'prior_blob' in r or 'previous_manifest_blob' in r))):
        prior = blob(git.read(manifest_path, transition['index_parent']))
    if manifest_path == 'sources/manifests/Rigger3Revised.yml' and 'exact_proposal_blob_match' in r:
        from validator import parse, encoded
        require(transition['index_pointer'] == r.get('registration_pointer'), 'optempo_transition_pointer')
        confirm = transaction['confirm']
        result = verify_bytes(receipt, snapshot, manifest_path, commit, blob(actual), prior,
                              semantic_commit=confirm['commit_sha'],
                              semantic_blob=confirm['readback_blob_sha'], confirm=confirm)
        before = parse(git.read(manifest_path, transition['index_parent']))
        after = parse(snapshot)
        require(isinstance(before, dict) and isinstance(before.get('verified_semantic_records'), list),
                'optempo_parent_registration_missing')
        entry = after['verified_semantic_records'].pop()
        require(entry['baseline_sha256'] == transaction.get('baseline_sha256'),
                'optempo_baseline_digest_mismatch')
        require(encoded(before) == encoded(after), 'optempo_index_not_single_append')
        return result
    if 'registration_key' in r:
        key = r['registration_key']
        require(isinstance(key, str) and transition['index_pointer'] == '/' +
                key.replace('~', '~0').replace('/', '~1'), 'inline_index_registration_pointer_mismatch')
    if 'exact_commit_and_branch_readback' in r:
        confirm = transaction['confirm']
        require(confirm['status'] == 'verified', 'inline_index_matrix_verified_confirm_required')
        return verify_bytes(receipt, snapshot, manifest_path, commit, blob(actual), prior,
                            semantic_commit=confirm['commit_sha'],
                            semantic_blob=confirm['readback_blob_sha'], confirm=confirm)
    return verify_bytes(receipt, snapshot, manifest_path, commit, blob(actual), prior,
                        confirm=transaction.get('confirm'))
