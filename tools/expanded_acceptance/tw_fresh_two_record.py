"""Owner-authorized, exact two-record fresh evidence; never original journal replay."""
import json
from index_transition import verify

LAYOUT = 'tw-owner-approved-fresh-two-records/v1'
MANIFEST = 'sources/manifests/TargetWastelands.yml'
SOURCE = 'source.fanpro-10653'
PDF_SHA = '31db497dcbe649eda35b596ed2dff9475241518027137c65f35ea720b03d0c6b'
REVIEW_SHA = 'd0aa40f899f26f25d603c15b5fba3ca66106bb26051bdb519bae674b120982eb'
APPROVAL_SHA = '7d4d7dc5fefc2b0532b1f082d89a9648489dd13d796f7a2a61e05ab47b945947'
DATE = '2026-12-05'
# Populated only from a separately approved, independently authored attestation.
TRUSTED_INDEPENDENT_ATTESTATIONS = frozenset()
PINS = {
    'rules/critters/target-wastelands-black-wasp-treatment.yml': (
        'rule.critters.target-wastelands-black-wasp-treatment', '119', '120',
        '31fe03e980d5cd42456aff6e85a8e864432addf9',
        '2f2a0de8af80ac3fac46e7bf5063a434f72b8bc0',
        'a896016a24849908d96f94aa1ee578d44e45e68b',
        '720e5eba1b2c47898cf8d4dc3dab8a3c14cd50a0', 'b9cdb4233f767857015d186019044aede059c53b', 21),
    'rules/magic/target-wastelands-sterile-shaman-qualification.yml': (
        'rule.magic.target-wastelands-sterile-shaman-qualification', '116', '117',
        '48db78a4981b40187e385f86c1cf2a8d75159276',
        '7d9b95500f7e53d42cd31f2d018de19fae951d00',
        '422f4483275862b2b37bfc1359ef152c10ea393b',
        '269007a0b848e973fad6b548416757f047d997b2', '720e5eba1b2c47898cf8d4dc3dab8a3c14cd50a0', 22),
}

def require(value, message):
    if not value:
        raise ValueError('tw_fresh_' + message)

def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate_attestation_key')
        result[key] = value
    return result


def bind(git, s, path, e, reviewer, custodian, parse, ptr, blob, sha, encoded, artifact, *, structural_only=False):
    require(path in PINS and (s.get('manifest'), s.get('id'), s.get('edition'), s.get('sha256'),
        s.get('catalog'), s.get('publisher'), s.get('physical_pages')) ==
        (MANIFEST, SOURCE, 'SR3', PDF_SHA, 'FanPro10653', 'FanPro', 138), 'scope_mismatch')
    require(set(e) == {'layout','owner_approval','dated_source_recheck','independent_attestation'} and
        e['layout'] == LAYOUT, 'invalid_evidence_shape')
    require(sha(artifact(e['owner_approval'])) == APPROVAL_SHA and
            sha(artifact(e['dated_source_recheck'])) == REVIEW_SHA, 'approved_evidence_digest_mismatch')
    attestation_raw = artifact(e['independent_attestation'])
    attestation_sha = sha(attestation_raw)
    a = json.loads(attestation_raw, object_pairs_hook=unique_pairs)
    require(set(a) == {'schema','dated_utc','source_recheck_sha256','owner_approval_sha256','paths',
        'inventory_reviewer','source_peer_reviewer','custodian','historical_journals_recovered'},
        'attestation_shape_mismatch')
    names = [reviewer, custodian, a['source_peer_reviewer']]
    require(all(isinstance(x, str) and x.strip() == x and x for x in names) and
            len({x.casefold() for x in names}) == 3 and
            a['inventory_reviewer'] == reviewer and a['custodian'] == custodian,
            'independent_roles_required')
    require(a['schema'] == LAYOUT and a['dated_utc'] == DATE and
            a['source_recheck_sha256'] == REVIEW_SHA and a['owner_approval_sha256'] == APPROVAL_SHA and
            a['paths'] == sorted(PINS) and a['historical_journals_recovered'] is False, 'attestation_scope_mismatch')
    record_id, printed, pdf, expected, origin, idx, idx_blob, parent_blob, i = PINS[path]
    raw = git.read(path)
    r = parse(raw)
    require(blob(raw) == expected and git.read(path,origin) == raw and
            (r['id'], r['source'], r['edition_scope'], r['printed_pages'],r['pdf_pages']) ==
            (record_id, SOURCE, 'SR3', printed, pdf), 'record_pin_mismatch')
    before = git.read(MANIFEST,idx)
    pointer = '/verified_semantic_records/' + str(i)
    historical = ptr(parse(before),pointer)
    actual = parse(git.read(MANIFEST))['verified_semantic_records']
    require([x for x in actual if x['path'] == path or x['id'] == record_id] == [historical],
            'missing_duplicate_or_superseded_registration')
    require((historical['printed_pages'],historical['pdf_pages'],historical['candidate_sha256'],
             historical['immutable_sha256'],historical['content_class']) ==
            (printed,pdf,sha(raw),sha(encoded({k:v for k,v in r.items() if k not in
             {'headline','summary','framing'}})),r['content_class'][0]), 'registration_pin_mismatch')
    transition = verify(git, MANIFEST, idx, pointer, (record_id,path,origin,expected),parse,ptr,blob)
    require(blob(before) == idx_blob and blob(git.read(MANIFEST,transition['index_parent'])) == parent_blob,
            'historical_manifest_pin_mismatch')
    trusted = attestation_sha in TRUSTED_INDEPENDENT_ATTESTATIONS
    require(trusted or structural_only, 'independent_attestation_not_trusted')
    return r, {'status':('consistent_owner_approved_fresh_evidence' if trusted else 'fresh_structural_diagnostic_only'),
         'independent_attestation_sha256':attestation_sha,
         'layout':LAYOUT,'transition':transition,'original_journal_recovered':False,
         'historical_prepare_replayed':False,'historical_confirm_replayed':False,
         'original_index_receipt_replayed':False,'historical_custody_attested':False,'formal_acceptance':False,'global_pages_advanced':0}
