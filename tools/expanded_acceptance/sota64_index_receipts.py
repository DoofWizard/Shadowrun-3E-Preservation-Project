"""Exact archived SOTA2064 correction index receipt adapter.

Only observed, source-local correction receipt shapes are admitted. Caller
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

NORSE = 'rules/magic/sota64-norse-runes-berserkers-p126-127.yml'
NORSE_RECORDS = {NORSE: ('rule.magic.sota64-norse-runes-berserkers-p126-127', [126, 127], [127, 128])}

POWERS = "rules/magic/sota64-adept-powers-p64-68.yml"
METAMAGIC = "rules/magic/sota64-adept-metamagic-p61-64.yml"
ADEPT_RECORDS = {
    POWERS: ("rule.magic.sota64-adept-powers-p64-68", [64, 68], [65, 69]),
    METAMAGIC: ("rule.magic.sota64-adept-metamagic-p61-64", [61, 64], [62, 65]),
}

WORD = "rules/magic/sota64-espionage-sound-barrier-word-recognition-p33.yml"
SENSORS = "equipment/sota64-vehicle-accessories-p39.yml"
EDGES = "options/character-creation/sota64-espionage-edges-flaws-p32-33.yml"
GAMES_RECORDS = {
    WORD: ("rule.magic.sota64-espionage-sound-barrier-word-recognition-p33", [33, 33], [34, 34]),
    SENSORS: ("equipment.sota64-vehicle-accessories-p39", [39, 39], [40, 40]),
    EDGES: ("option.character-creation.sota64-espionage-edges-flaws-p32-33", [32, 33], [33, 34]),
}
SATELLITE = 'rules/espionage/sota64-satellite-imagery-p30-32.yml'
SATELLITE_RECORDS = {SATELLITE: ('rule.espionage.sota64-satellite-imagery-p30-32', [30, 32], [31, 33])}
GAMES_CLASSES = {WORD: 'rule_exact', SENSORS: 'equipment_stat', EDGES: 'character_option'}
GAMES_SCHEMAS = {WORD: 'word-recognition', SENSORS: 'sensor-options', EDGES: 'espionage-edges'}


def require(ok, code):
    if not ok:
        raise ValueError(code)


def pin(value, size=40):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{%d}' % size, value) is not None


def folios(span):
    return str(span[0]) if span[0] == span[1] else f'{span[0]}-{span[1]}'


def adapt(receipt, snapshot, manifest_path, confirm, *, parse, semantic_raw=None, index_pointer=None):
    require(manifest_path == MANIFEST and isinstance(receipt, dict),
            'sota64_index_receipt_schema_mismatch')
    require(isinstance(confirm, dict) and confirm.get('protocol') == 'sr3-gate/v1' and
            confirm.get('status') == 'verified' and confirm.get('source') == SOURCE and
            confirm.get('pdf_sha256') == PDF_SHA, 'sota64_index_verified_source_required')
    path = confirm.get('path')
    require(isinstance(path, str) and path in (RECORDS | ADEPT_RECORDS | GAMES_RECORDS | NORSE_RECORDS | SATELLITE_RECORDS),
            'sota64_index_record_path_unsupported')
    armor = 'registration_index_zero_based' in receipt
    if armor:
        required = {'semantic_commit', 'semantic_blob', 'semantic_readback_bytes',
                    'semantic_commit_and_main_exact', 'index_commit', 'index_blob',
                    'index_readback_bytes', 'index_commit_and_main_exact',
                    'registration_index_zero_based', 'global_pages'}
        require(path == SENSORS and set(receipt) == required,
                'sota64_armor_receipt_schema_mismatch')
        require(receipt['semantic_commit_and_main_exact'] is True and
                receipt['index_commit_and_main_exact'] is True and
                type(receipt['global_pages']) is int and receipt['global_pages'] == 0,
                'sota64_armor_readback_missing')
        require((receipt['semantic_commit'], receipt['semantic_blob']) ==
                (confirm.get('commit_sha'), confirm.get('readback_blob_sha')),
                'sota64_armor_semantic_identity_mismatch')
        require(isinstance(semantic_raw, bytes) and
                type(receipt['semantic_readback_bytes']) is int and
                receipt['semantic_readback_bytes'] == len(semantic_raw) and
                hashlib.sha1(f'blob {len(semantic_raw)}\0'.encode() + semantic_raw).hexdigest() == receipt['semantic_blob'] and
                hashlib.sha256(semantic_raw).hexdigest() == confirm.get('candidate_sha256'),
                'sota64_armor_semantic_bytes_mismatch')
        require(type(receipt['index_readback_bytes']) is int and
                receipt['index_readback_bytes'] == len(snapshot), 'sota64_armor_index_bytes_mismatch')
        n = receipt['registration_index_zero_based']
        require(type(n) is int and n >= 0 and index_pointer == f'/verified_semantic_records/{n}',
                'sota64_armor_registration_pointer_mismatch')
        commit, blob = receipt['index_commit'], receipt['index_blob']
        schema = 'sota64-armor-hit-index-receipt/v1'
    elif path == NORSE:
        required = {'commit_sha', 'blob_sha', 'manifest_sha256', 'semantic_commit',
                    'semantic_blob', 'committed_readback_exact', 'live_readback_exact',
                    'contiguous_advance'}
        require(set(receipt) == required, 'sota64_index_receipt_schema_mismatch')
        require(receipt['committed_readback_exact'] is True and
                receipt['live_readback_exact'] is True and
                receipt['contiguous_advance'] is False, 'sota64_index_original_readback_missing')
        require((receipt['semantic_commit'], receipt['semantic_blob']) ==
                (confirm.get('commit_sha'), confirm.get('readback_blob_sha')),
                'sota64_index_semantic_identity_mismatch')
        require(receipt['manifest_sha256'] == hashlib.sha256(snapshot).hexdigest(),
                'sota64_index_snapshot_digest_mismatch')
        commit, blob = receipt['commit_sha'], receipt['blob_sha']
        schema = 'sota64-norse-index-receipt/v1'
    elif path in (METAMAGIC, SATELLITE):
        required = {'status', 'index_commit_sha', 'index_blob_sha', 'index_sha256',
                    'semantic_commit_sha', 'semantic_blob_sha', 'record_id', 'source',
                    'exact_bytes_match', 'global_contiguous_pages'}
        require(set(receipt) == required, 'sota64_index_receipt_schema_mismatch')
        require(receipt['status'] == 'verified' and receipt['exact_bytes_match'] is True and
                type(receipt['global_contiguous_pages']) is int and receipt['global_contiguous_pages'] == 0,
                'sota64_index_original_readback_missing')
        require((receipt['source'], receipt['record_id'], receipt['semantic_commit_sha'],
                 receipt['semantic_blob_sha']) == (SOURCE, confirm.get('record_id'),
                 confirm.get('commit_sha'), confirm.get('readback_blob_sha')),
                'sota64_index_semantic_identity_mismatch')
        require(receipt['index_sha256'] == hashlib.sha256(snapshot).hexdigest(),
                'sota64_index_snapshot_digest_mismatch')
        commit, blob = receipt['index_commit_sha'], receipt['index_blob_sha']
        schema = ('sota64-adept-metamagic-index-receipt/v1' if path == METAMAGIC else
                  'sota64-satellite-scope-index-receipt/v1')
    else:
        required = {'path', 'commit_sha', 'content_sha', 'blob_sha', 'live_and_committed_readbacks_equal'}
        if path == SENSORS:
            required |= {'local_exact_blob_matches', 'prior_index_409_resolved'}
        elif path == EDGES:
            required = (required - {'content_sha'}) | {'local_exact_blob_matches'}
        require(set(receipt) == required, 'sota64_index_receipt_schema_mismatch')
        require(receipt['path'] == MANIFEST and receipt['live_and_committed_readbacks_equal'] is True,
                'sota64_index_original_readback_missing')
        if path in (SENSORS, EDGES):
            require(receipt['local_exact_blob_matches'] is True, 'sota64_index_original_local_readback_missing')
        if path == SENSORS:
            require(receipt['prior_index_409_resolved'] is True, 'sota64_index_conflict_disposition_missing')
        commit, blob = receipt['commit_sha'], receipt['blob_sha']
        if 'content_sha' in required:
            require(receipt['content_sha'] == blob, 'sota64_index_pin_or_alias_mismatch')
        if path in GAMES_RECORDS:
            schema = 'sota64-' + GAMES_SCHEMAS[path] + '-index-receipt/v1'
        else:
            schema = ('sota64-adept-powers-index-receipt/v1' if path == POWERS else
                      'sota64-old-world-magic-index-receipt/v1')
    require(pin(commit) and pin(blob), 'sota64_index_pin_or_alias_mismatch')
    require(hashlib.sha1(f'blob {len(snapshot)}\0'.encode() + snapshot).hexdigest() == blob,
            'sota64_index_snapshot_blob_mismatch')
    rid, printed, pdf = (RECORDS | ADEPT_RECORDS | GAMES_RECORDS | NORSE_RECORDS | SATELLITE_RECORDS)[path]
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
                'content_class': GAMES_CLASSES.get(path, 'rule_exact'), 'commit': confirm['commit_sha'],
                'blob': confirm['readback_blob_sha'], 'gate': 'verified', 'contiguous_advance': False}
    entry = matches[0]
    if armor:
        require(n < len(regs) and regs[n] is entry, 'sota64_armor_registration_pointer_mismatch')
    require(set(entry) == set(expected) and all(type(entry[k]) is type(v) and entry[k] == v
            for k, v in expected.items()) and all(type(n) is int for n in entry['range_printed'] + entry['range_pdf']),
            'sota64_index_registration_mismatch')
    # The original compact receipt does not assert an index parent digest.
    # Full Git transition verification remains external; do not invent one.
    return commit, blob, MANIFEST, None, schema
