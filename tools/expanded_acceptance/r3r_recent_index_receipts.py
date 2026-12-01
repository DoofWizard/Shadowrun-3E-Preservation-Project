"""Read-only adapter for observed FanPro10662 original receipt layouts.

This validates retained transaction/index evidence, not the accuracy of an
original-page transcription. The existing production Git transition, review,
editorial, custody and source acceptance checks remain mandatory.
"""
import hashlib
import io
import json
import re
import zipfile

MANIFEST = 'sources/manifests/Rigger3Revised.yml'
SOURCE = 'source.fanpro-10662'
SOURCE_SHA = '88c3670ad4f39efebb1ee0545c222e4153bc4a5e1114e138e063e4f845a36909'
REGS = 'verified_semantic_records'
GRIDLINK = frozenset(('index_commit', 'index_blob', 'previous_manifest_blob',
                     'historical_exact', 'live_exact', 'registrations'))
COMPACT = frozenset(('commit_sha', 'blob_sha', 'previous_manifest_blob',
                     'exact_commit_and_live_readback', 'verified_semantic_records'))
INTERMEDIATE = frozenset(('semantic_commit', 'semantic_blob', 'index_commit',
                         'index_blob', 'prior_blob', 'exact_historical_readback',
                         'exact_live_readback', 'registered_before', 'registered_after'))
LATEST = frozenset(('semantic_commit', 'semantic_blob',
                   'semantic_exact_historical_and_live_readback', 'manifest_before',
                   'index_commit', 'index_blob', 'index_exact_historical_and_live_readback',
                   'registrations_before', 'registrations_after', 'global_page_credit',
                   'prewrite_archive_sha256'))
CATALOG_ENTRY = frozenset(('index_commit', 'manifest_blob', 'prior_blob',
                           'historical_exact', 'live_exact', 'registration', 'global_page_credit'))
CATALOG_AUTO = frozenset(('semantic_commit', 'semantic_blob', 'semantic_historical_live_base64_equal',
                          'index_commit', 'index_blob', 'index_direct_manifest_only_successor',
                          'index_exact_historical_live_readback', 'local_index_snapshot_git_blob_verified',
                          'prior_manifest_blob', 'prewrite_archive_sha256',
                          'prewrite_archive_byte_identical_readback', 'registration_count', 'global_pages_advanced'))
ENTRY_KEYS = frozenset(('id', 'path', 'range_printed', 'range_pdf', 'content_class',
                       'commit', 'blob', 'baseline_sha256', 'candidate_sha256',
                       'immutable_sha256', 'original_source_sha256', 'gate',
                       'contiguous_advance'))
# Narrow source/record identities for the actual independently observed schemas.
RECORDS = {
    'rules/vehicles/r3-revised-autonav-gps-qualification-p13.yml':
        (GRIDLINK, 'rule.vehicles.r3-revised-autonav-gps-qualification-p13', (13, 13), (15, 15), 'rule_exact'),
    'rules/vehicles/r3-revised-multiple-build-repair-tests-p24.yml':
        (COMPACT, 'rule.vehicles.r3-revised-multiple-build-repair-tests-p24', (24, 24), (26, 26), 'rule_exact'),
    'rules/vehicles/r3-revised-new-skill-build-repair-markers-p24.yml':
        (COMPACT, 'rule.vehicles.r3-revised-new-skill-build-repair-markers-p24', (24, 24), (26, 26), 'rule_exact'),
    'rules/vehicles/r3-revised-modification-example-capacity-p112.yml':
        (COMPACT, 'rule.vehicles.r3-revised-modification-example-capacity-p112', (112, 112), (114, 114), 'rule_exact'),
    'rules/vehicles/r3-revised-mechanic-scheduling-p124.yml':
        (COMPACT, 'rule.vehicles.r3-revised-mechanic-scheduling-p124', (124, 124), (126, 126), 'rule_exact'),
    'rules/vehicles/r3-revised-trode-control-qualifications-p25.yml':
        (COMPACT, 'rule.vehicles.r3-revised-trode-control-qualifications-p25', (25, 25), (27, 27), 'rule_exact'),
    'options/vehicles/r3-revised-robot-drone-phobia-condition-p25.yml':
        (GRIDLINK, 'option.vehicles.r3-revised-robot-drone-phobia-condition-p25', (25, 25), (27, 27), 'character_option'),
    'rules/vehicles/r3-revised-rigging-task-pool-qualifications-p25.yml':
        (GRIDLINK, 'rule.vehicles.r3-revised-rigging-task-pool-qualifications-p25', (25, 25), (27, 27), 'rule_exact'),
    'rules/vehicles/r3-revised-gridlink-operation-p16.yml':
        (GRIDLINK, 'rule.vehicles.r3-revised-gridlink-operation-p16', (16, 16), (18, 18), 'rule_exact'),
    'rules/vehicles/r3-revised-fictional-host-classifications-p17.yml':
        (INTERMEDIATE, 'rule.vehicles.r3-revised-fictional-host-classifications-p17', (17, 17), (19, 19), 'rule_exact'),
    'rules/vehicles/r3-revised-extended-range-game-resolution-p56-57.yml':
        (INTERMEDIATE, 'rule.vehicles.r3-revised-extended-range-game-resolution-p56-57', (56, 57), (58, 59), 'rule_exact'),
    'equipment/vehicles/r3-revised-zeppelin-catalogue-qualifiers-p192.yml':
        (INTERMEDIATE, 'equipment.vehicles.r3-revised-zeppelin-catalogue-qualifiers-p192', (192, 192), (194, 194), 'equipment_stat'),
    'equipment/vehicles/r3-revised-special-vehicle-catalogue-qualifiers-p193.yml':
        (INTERMEDIATE, 'equipment.vehicles.r3-revised-special-vehicle-catalogue-qualifiers-p193', (193, 193), (195, 195), 'equipment_stat'),
    'rules/vehicles/r3-revised-fuel-code-economy-units-p61-62.yml':
        (LATEST, 'rule.vehicles.r3-revised-fuel-code-economy-units-p61-62', (61, 62), (63, 64), 'rule_exact'),
    'rules/vehicles/r3-revised-body-nominal-mass-p61-62.yml':
        (LATEST, 'rule.vehicles.r3-revised-body-nominal-mass-p61-62', (61, 62), (63, 64), 'rule_exact'),
    'rules/vehicles/r3-revised-drone-setup-warmup-p62.yml':
        (LATEST, 'rule.vehicles.r3-revised-drone-setup-warmup-p62', (62, 62), (64, 64), 'rule_exact'),
    'equipment/vehicles/r3-revised-submarine-seal-inclusions-p205.yml':
        (LATEST, 'equipment.vehicles.r3-revised-submarine-seal-inclusions-p205', (205, 205), (207, 207), 'equipment_stat'),
}


# Observed catalog append receipts; no blanket permission for vehicle paths.
CATALOG_RECORDS = {
    'equipment/vehicles/r3-revised-medical-aircraft-catalog-qualifications-p185-186.yml':
        (CATALOG_ENTRY, 'equipment.vehicles.r3-revised-medical-aircraft-catalog-qualifications-p185-186', (185, 186), (187, 188), 'equipment_stat'),
    'equipment/vehicles/r3-revised-princess-victoria-minimum-crew-p188.yml':
        (CATALOG_ENTRY, 'equipment.vehicles.r3-revised-princess-victoria-minimum-crew-p188', (188, 188), (190, 190), 'equipment_stat'),
    'equipment/vehicles/r3-revised-submersible-operating-qualifications-p189-190.yml':
        (CATALOG_ENTRY, 'equipment.vehicles.r3-revised-submersible-operating-qualifications-p189-190', (189, 190), (191, 192), 'equipment_stat'),
    'equipment/vehicles/r3-revised-eagle-market-economy-p191.yml':
        (CATALOG_ENTRY, 'equipment.vehicles.r3-revised-eagle-market-economy-p191', (191, 191), (193, 193), 'equipment_stat'),
    'equipment/vehicles/r3-revised-autogyro-catalog-load-p184.yml':
        (CATALOG_AUTO, 'equipment.vehicles.r3-revised-autogyro-catalog-load-p184', (184, 184), (186, 186), 'equipment_stat'),
}


def require(ok, code):
    if not ok:
        raise ValueError('r3r_recent_' + code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()


def pin(value, size=40):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{' + str(size) + r'}', value) is not None


def typed(a, b):
    """Exact recursive types; Python bool/int equality must not pass."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(typed(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(typed(x, y) for x, y in zip(a, b))
    return a == b


def pairs(items):
    out = {}
    for k, v in items:
        require(k not in out, 'duplicate_plan_key')
        out[k] = v
    return out


def is_recent(receipt):
    return isinstance(receipt, dict) and frozenset(receipt) in (GRIDLINK, COMPACT, INTERMEDIATE, LATEST, CATALOG_ENTRY, CATALOG_AUTO)


def folios(span):
    return str(span[0]) if span[0] == span[1] else f'{span[0]}-{span[1]}'


def original_zip(raw, expected_sha, journal):
    require(isinstance(raw, bytes), 'original_prewrite_zip_required')
    require(pin(expected_sha, 64) and sha(raw) == expected_sha, 'prewrite_zip_digest_mismatch')
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            members = z.infolist()
            names = [n.filename for n in members]
            require(len(names) == len(set(names)), 'prewrite_zip_duplicate_member')
            require(len(names) <= 64 and sum(n.file_size for n in members) <= 8 * 1024 * 1024,
                    'prewrite_zip_size_limit')
            require(not any(n.flag_bits & 1 for n in members), 'prewrite_zip_encrypted_member')
            require(z.testzip() is None, 'prewrite_zip_corrupt_member')
            for k, filename in (('baseline', 'baseline.yml'), ('candidate', 'candidate.yml'), ('plan', 'plan.json')):
                require('journal/' + filename in names and z.read('journal/' + filename) == journal[k],
                        'prewrite_zip_journal_mismatch:' + k)
    except (zipfile.BadZipFile, RuntimeError, OSError, NotImplementedError) as exc:
        raise ValueError('r3r_recent_prewrite_zip_invalid') from exc


def adapt(receipt, snapshot, manifest_path, confirm, parent_blob, *,
          parent_snapshot, journal, parse, prewrite_zip=None):
    """Return exact original index pins; actual Git and source review are separate."""
    require(manifest_path == MANIFEST and is_recent(receipt), 'receipt_schema')
    keys = frozenset(receipt)
    require(isinstance(confirm, dict) and confirm.get('protocol') == 'sr3-gate/v1'
            and confirm.get('status') == 'verified' and confirm.get('source') == SOURCE
            and confirm.get('pdf_sha256') == SOURCE_SHA, 'verified_source_confirm_required')
    path = confirm.get('path')
    records = {**RECORDS, **CATALOG_RECORDS}
    require(isinstance(path, str) and path in records, 'record_path')
    shape, record_id, printed, pdf, cls = records[path]
    require(keys == shape, 'record_receipt_shape')
    require((confirm.get('record_id'), confirm.get('printed_pages'), confirm.get('pdf_pages')) ==
            (record_id, folios(printed), folios(pdf)), 'record_scope')
    sc, sb = confirm.get('commit_sha'), confirm.get('readback_blob_sha')
    require(pin(sc) and pin(sb) and confirm.get('expected_blob_sha') == sb
            and pin(confirm.get('candidate_sha256'), 64) and pin(confirm.get('immutable_sha256'), 64),
            'semantic_pins')
    index_commit = receipt['commit_sha'] if keys == COMPACT else receipt['index_commit']
    index_blob = receipt['blob_sha' if keys == COMPACT else 'manifest_blob' if keys == CATALOG_ENTRY else 'index_blob']
    require(pin(index_commit) and pin(index_blob), 'index_pins')
    if keys == GRIDLINK:
        prior, schema = receipt['previous_manifest_blob'], 'r3r-gridlink-append-index-receipt/v1'
        require(receipt['historical_exact'] is True and receipt['live_exact'] is True, 'readback_flags')
    elif keys == COMPACT:
        prior, schema = receipt['previous_manifest_blob'], 'r3r-compact-append-index-receipt/v1'
        require(receipt['exact_commit_and_live_readback'] is True, 'readback_flags')
    elif keys == INTERMEDIATE:
        prior, schema = receipt['prior_blob'], 'r3r-intermediate-append-index-receipt/v1'
        require(receipt['exact_historical_readback'] is True and receipt['exact_live_readback'] is True,
                'readback_flags')
    elif keys == CATALOG_ENTRY:
        prior, schema = receipt['prior_blob'], 'r3r-catalog-entry-append-index-receipt/v1'
        require(receipt['historical_exact'] is True and receipt['live_exact'] is True, 'readback_flags')
        require(type(receipt['global_page_credit']) is int and receipt['global_page_credit'] == 0,
                'global_page_credit')
    elif keys == CATALOG_AUTO:
        prior, schema = receipt['prior_manifest_blob'], 'r3r-catalog-archive-append-index-receipt/v1'
        require(all(receipt[k] is True for k in ('semantic_historical_live_base64_equal',
                    'index_direct_manifest_only_successor', 'index_exact_historical_live_readback',
                    'local_index_snapshot_git_blob_verified', 'prewrite_archive_byte_identical_readback')),
                'readback_flags')
        require(type(receipt['global_pages_advanced']) is int and receipt['global_pages_advanced'] == 0,
                'global_page_credit')
    else:
        prior, schema = receipt['manifest_before'], 'r3r-archive-pinned-append-index-receipt/v1'
        require(receipt['semantic_exact_historical_and_live_readback'] is True and
                receipt['index_exact_historical_and_live_readback'] is True, 'readback_flags')
        require(type(receipt['global_page_credit']) is int and receipt['global_page_credit'] == 0,
                'global_page_credit')
    if keys in (INTERMEDIATE, LATEST, CATALOG_AUTO):
        require((receipt['semantic_commit'], receipt['semantic_blob']) == (sc, sb), 'semantic_identity')
    require(pin(prior) and pin(parent_blob) and prior == parent_blob
            and isinstance(parent_snapshot, bytes) and blob(parent_snapshot) == prior, 'parent_snapshot_pin')
    require(isinstance(snapshot, bytes) and blob(snapshot) == index_blob, 'snapshot_pin')
    before, after = parse(parent_snapshot), parse(snapshot)
    source = {'id': SOURCE, 'source_pdf_sha256': SOURCE_SHA, 'catalog_number': 'FanPro10662',
              'edition': 'Shadowrun Third Edition', 'publisher': 'FanPro'}
    require(all(isinstance(doc, dict) and all(doc.get(k) == v for k, v in source.items())
                for doc in (before, after)), 'manifest_source_identity')
    old, new = before.get(REGS), after.get(REGS)
    require(isinstance(old, list) and isinstance(new, list) and len(new) == len(old) + 1
            and typed(new[:-1], old), 'non_append_registration')
    require(typed({k:v for k,v in before.items() if k != REGS},
                  {k:v for k,v in after.items() if k != REGS}), 'unrelated_manifest_change')
    if keys == GRIDLINK:
        require(type(receipt['registrations']) is int and receipt['registrations'] == len(new), 'registration_count')
    elif keys == COMPACT:
        require(type(receipt['verified_semantic_records']) is int and receipt['verified_semantic_records'] == len(new), 'registration_count')
    elif keys == CATALOG_ENTRY:
        require(typed(receipt['registration'], new[-1]), 'receipt_registration_identity')
    elif keys == CATALOG_AUTO:
        require(type(receipt['registration_count']) is int and receipt['registration_count'] == len(new), 'registration_count')
    else:
        a, b = ('registered_before', 'registered_after') if keys == INTERMEDIATE else ('registrations_before', 'registrations_after')
        require(type(receipt[a]) is int and type(receipt[b]) is int
                and (receipt[a], receipt[b]) == (len(old), len(new)), 'registration_count')
    entry = new[-1]
    require(isinstance(entry, dict) and frozenset(entry) == ENTRY_KEYS, 'registration_fields')
    require(sum(isinstance(x, dict) and (x.get('id') == record_id or x.get('path') == path)
                for x in new) == 1, 'duplicate_registration')
    require(isinstance(journal, dict) and set(journal) == {'baseline', 'candidate', 'plan'}
            and all(isinstance(x, bytes) for x in journal.values()), 'original_journal_required')
    plan = json.loads(journal['plan'], object_pairs_hook=pairs)
    require(isinstance(plan, dict) and plan.get('status') == 'preflighted'
            and typed({**plan, 'status': 'verified', 'commit_sha': sc, 'readback_blob_sha': sb}, confirm),
            'plan_confirm_identity')
    require(sha(journal['candidate']) == confirm['candidate_sha256'] and blob(journal['candidate']) == sb,
            'candidate_bytes')
    expected = {'id': record_id, 'path': path, 'range_printed': list(printed), 'range_pdf': list(pdf),
                'content_class': cls, 'commit': sc, 'blob': sb, 'baseline_sha256': sha(journal['baseline']),
                'candidate_sha256': confirm['candidate_sha256'], 'immutable_sha256': confirm['immutable_sha256'],
                'original_source_sha256': SOURCE_SHA, 'gate': 'verified', 'contiguous_advance': False}
    require(typed(entry, expected), 'registration_identity_or_digest')
    if keys in (LATEST, CATALOG_AUTO):
        original_zip(prewrite_zip, receipt['prewrite_archive_sha256'], journal)
    return index_commit, index_blob, manifest_path, prior, schema


def verify_artifact_bundle(receipt, receipt_raw, snapshot, manifest_path, transaction,
                           transition, parent_snapshot, *, parse, artifact):
    """Bind recent receipts after the production actual-Git transition check."""
    require(transition.get('status') == 'new_or_changed_verified_registration'
            and transition.get('index_commit') == transaction.get('index_commit'), 'actual_transition_required')
    require(typed(json.loads(receipt_raw, object_pairs_hook=pairs), receipt), 'receipt_bytes')
    require(isinstance(transaction.get('prewrite_journal_artifact'), dict), 'original_journal_required')
    j = transaction['prewrite_journal_artifact']
    require(all(k in j for k in ('baseline', 'candidate', 'plan')), 'original_journal_required')
    journal = {k: artifact(j[k]) for k in ('baseline', 'candidate', 'plan')}
    archive = None
    if frozenset(receipt) in (LATEST, CATALOG_AUTO):
        require('historical_prewrite_zip_artifact' in transaction, 'original_prewrite_zip_required')
        archive = artifact(transaction['historical_prewrite_zip_artifact'])
    if frozenset(receipt) in (CATALOG_ENTRY, CATALOG_AUTO):
        require(isinstance(transaction.get('confirm'), dict) and
                transition.get('index_parent') == transaction['confirm'].get('commit_sha'),
                'direct_semantic_index_successor')
    index_commit, index_blob, path, prior, schema = adapt(
        receipt, snapshot, manifest_path, transaction.get('confirm'), blob(parent_snapshot),
        parent_snapshot=parent_snapshot, journal=journal, parse=parse, prewrite_zip=archive)
    require((index_commit, index_blob, path) == (transaction['index_commit'], blob(snapshot), manifest_path),
            'actual_index_identity')
    require(transition.get('index_pointer') == '/' + REGS + '/' + str(len(parse(snapshot)[REGS]) - 1),
            'actual_index_pointer')
    return {'status': 'consistent_original_index_artifacts', 'schema': schema,
            'index_commit': index_commit, 'index_blob': index_blob,
            'receipt_sha256': sha(receipt_raw), 'snapshot_sha256': sha(snapshot),
            'receipt_prior_blob': prior, 'receipt_prior_blob_checked': True,
            'formal_acceptance': False}
