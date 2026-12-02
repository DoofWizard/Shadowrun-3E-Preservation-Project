"""Read-only verification of the exact FASA7907 p30 and p89 correction histories.

Original archive consistency is distinct from independent historical custody
and full original-page inventory. This diagnostic never issues acceptance.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from mits_compact_receipt import SOURCE, SOURCE_SHA, MANIFEST, blob, sha, exact, load, parse, need
from mits_elemental_acceptance import IDENTITY, LIST, append_only, parent, pointer
from mits_spirit_staged_receipt import archive
from index_transition import verify as transition, _registrations

WARD = 'rules/magic/astral-security-wards.yml'
PATROL = 'rules/magic/astral-security-patrolling.yml'
SKILLS = 'rules/magic/awakened-skill-restrictions.yml'
LEGACY = {SKILLS: '106623bb929267bc3522ce8084b1a0165abeaa16', WARD: '32f4379167911b6fb8c1b919f5ede514db7b2893', PATROL: 'b88574b6989d1fafa1589d6f5d7c26a606919cb6'}
# Each tuple: semantic commit, index commit, archive pair digests.
HISTORY = {
    SKILLS: (('6401c95dfd7bcdee86bdf35ac6f1318e02265ece', 'b55c12e5763ab4fe4cb98b83b35997769d880bfe', 'b3e3253370a98916d697831d7623c5d2c2257e34cb8c420c4f93008046b7c981', '76986ef685e181f69b69264ebb86428b55e5e2c3ee68a33e2d02eb9a2473d3f0'),),
    WARD: (
        ('de2bbb4e399586fdac40c8472bb43d42346dc618', '94f1e0aff5769abbd956fcd961abff05d40b03ab', '98ff3687a0572a4271d97d5aef5ee0f1257faf3ae0bd97fb0a70552cb43fdeca', 'eb5b868a3370af03c8d7f6a1494be8695a039cf9f9c37089f06f970a84393100'),
        ('95fc1dd8ba10b06c6e01b1a3b6ac7e0e4be1c496', '6439a7ea5f4e9c40bdc0a333aeb1ad61d6900b90', '6afbbddd74ae147516970130e74d7205f40a947afd9b65b00655c7a98e84e8e8', '921aab572c644529b8ed5a6245aa78d27e4fa2f0761172d4d09baad6ae53c60b'),
    ),
    PATROL: (('51833c4374f825ae5740b5419e5a376590bbb7c8', 'c2594e89864c205f0c8f3c4f1524b4cdd44ce546', 'c39701fb10bfb56014a3a82b392824e64ed2504addec08b8162afd4679de92a9', 'f1d995c1c38b230f4bf08b619dff457043791b3d4a07016e545da38dbd7075db'),),
}
INTERVENING = '6604946b224a7e9b0bbce366437b45db10518a0c'
IMAGE_SHA = '75951766c7175bb524e8ecbeb3740952df383f5c6e0b15891f3b5d1d4a2a001c'
PRE = {'stage.json', 'review.json', 'journal/baseline.yml', 'journal/candidate.yml', 'journal/plan.json'}
POST = PRE | {'baseline.yml', 'candidate.yml', 'confirm.json', 'index-addition.yml', 'index.json', 'manifest-candidate.yml', 'source-verify-after.json'}


def scope(source, path):
    return isinstance(source, dict) and isinstance(path, str) and path in HISTORY and all(k in source and exact(source[k], v) for k, v in IDENTITY.items())


def matches(obj, expected, reason):
    need(isinstance(obj, dict) and all(k in obj and exact(obj[k], v) for k, v in expected.items()), reason)


def verify_history(git, source, path, archives):
    need(scope(source, path), 'astral_security_source_or_path')
    chain = HISTORY[path]
    need(len(archives) == len(chain) * 2, 'astral_security_original_chain_required')
    need(git.run('rev-parse', '--is-shallow-repository').strip() == b'false', 'astral_security_full_history_required')
    need(git.run('rev-list', '--full-history', git.head, '--', path).decode().split() == [c[0] for c in reversed(chain)] + [LEGACY[path]], 'astral_security_unreviewed_path_history')
    pp, pdf, image_sha = (30, 31, '475e49491707cc19e86474e63d3826a54e27f20746e448c26ae2818df55609d0') if path == SKILLS else (89, 90, IMAGE_SHA)
    prior = git.read(path, LEGACY[path])
    rid = 'rule.magic.' + Path(path).stem
    matches(parse(prior), {'id': rid}, 'astral_security_legacy_identity')
    need(parse(prior)['effective']['source'] == SOURCE, 'astral_security_legacy_source')
    history = []
    prior_registrations = []
    for i, (sem, idx, pre_sha, post_sha) in enumerate(chain):
        later = path == WARD and i == 1
        a = archive(archives[2*i], pre_sha, PRE)
        b = archive(archives[2*i+1], post_sha, POST | (set() if later else {'readback.yml'}))
        need(all(a[n] == b[n] for n in PRE), 'astral_security_prewrite_changed')
        base, raw = a['journal/baseline.yml'], a['journal/candidate.yml']
        need(base == b['baseline.yml'] and raw == b['candidate.yml'], 'astral_security_duplicate_member_mismatch')
        if not later:
            need(raw == b['readback.yml'], 'astral_security_archived_readback_mismatch')
        cls = 'rule_procedure' if path == WARD else 'rule_exact'
        matches(parse(raw), {'id': rid, 'source': SOURCE, 'printed_pages': str(pp), 'pdf_pages': str(pdf), 'edition_scope': 'SR3', 'content_class': [cls]}, 'astral_security_record_identity')
        plan, confirm, review, stage = (load(a['journal/plan.json']), load(b['confirm.json']), load(a['review.json']), load(a['stage.json']))
        matches(plan, {'protocol': 'sr3-gate/v1', 'status': 'preflighted', 'path': path, 'record_id': rid, 'source': SOURCE, 'pdf_sha256': SOURCE_SHA, 'printed_pages': str(pp), 'pdf_pages': str(pdf), 'candidate_sha256': sha(raw), 'expected_blob_sha': blob(raw)}, 'astral_security_plan_identity')
        need(exact(confirm, {**plan, 'status': 'verified', 'commit_sha': sem, 'readback_blob_sha': blob(raw)}), 'astral_security_confirm_mismatch')
        matches(stage, {'status': 'staged', 'baseline_sha256': sha(base), 'plan': plan}, 'astral_security_stage_mismatch')
        matches(review, {'printed_page': pp, 'pdf_page': pdf, 'prior_blob': blob(prior)}, 'astral_security_review_scope')
        hash_key = 'source_pdf_sha256' if path == WARD and not later else 'source_sha256'
        matches(review, {hash_key: SOURCE_SHA, 'original_render_sha256' if later else 'image_sha256': image_sha, 'source': 'FASA7907 Magic in the Shadows, FASA Corporation, SR3' if later else SOURCE}, 'astral_security_review_identity')
        need(bool(review.get('source_review' if later else 'review')), 'astral_security_review_missing')
        matches(load(b['source-verify-after.json']), {'status': 'source_pdf_hash_verified', 'source': SOURCE, 'sha256': SOURCE_SHA}, 'astral_security_source_receipt')
        git.changed(path, sem); git.changed(MANIFEST, idx)
        git.ancestor(sem, idx); git.ancestor(idx, git.head)
        need(prior == git.read(path, parent(git, sem)) and raw == git.read(path, sem) == git.read(path, idx), 'astral_security_historical_bytes')
        ip = parent(git, idx)
        if later:
            need(ip == INTERVENING and parent(git, ip) == sem, 'astral_security_intervening_commit')
            git.changed('tools/expanded_acceptance/test_r3r_alt_catalog_edition.py', ip)
            need(git.read(path, ip) == raw and git.read(MANIFEST, ip) == git.read(MANIFEST, sem), 'astral_security_intervening_change')
            git.ancestor(chain[i-1][1], sem)
        else:
            need(ip == sem, 'astral_security_index_parent')
        mr = b['manifest-candidate.yml']
        need(mr == git.read(MANIFEST, idx), 'astral_security_index_snapshot')
        old, new, live = map(parse, (git.read(MANIFEST, ip), mr, git.read(MANIFEST)))
        for m in (old, new, live):
            matches(m, {'id': SOURCE, 'catalog_number': 'FASA7907', 'publisher': 'FASA Corporation', 'edition': 'SR3', 'source_pdf_sha256': SOURCE_SHA}, 'astral_security_manifest_identity')
        key = '/' + LIST + '/' + str(len(old[LIST]))
        append_only(old, new, key)
        row = parse(b['index-addition.yml'])
        need(isinstance(row, list) and len(row) == 1 and exact(row[0], pointer(new, key)) and exact(row[0], pointer(live, key)), 'astral_security_index_addition')
        matches(row[0], {'record_id': rid, 'path': path, 'commit': sem, 'blob': blob(raw), 'gate': 'verified', 'range_printed': [pp,pp], 'range_pdf': [pdf,pdf], 'candidate_sha256': sha(raw), 'immutable_sha256': plan['immutable_sha256'], 'source_sha256': SOURCE_SHA, 'prior_blob': blob(prior), 'original_image_review': 'complete_for_record', 'global_page_credit': 0}, 'astral_security_registration')
        receipt = load(b['index.json'])
        if later:
            matches(receipt, {'status': 'verified_indexed', 'commit': idx, 'blob': blob(mr), 'exact_connector_readback': True, 'prior_manifest_blob': blob(git.read(MANIFEST, ip)), 'registration_pointer': key, 'semantic_commit': sem, 'semantic_blob': blob(raw), 'manifest_bytes': len(mr), 'semantic_readback_blob_matches_prepared': True}, 'astral_security_successor_index_receipt')
            need(isinstance(receipt.get('prewrite_archive_library_id'), str) and bool(receipt['prewrite_archive_library_id']), 'astral_security_archive_locator_missing')
        else:
            need(exact(receipt, {'commit': idx, 'manifest_blob': blob(mr), 'exact_readback': True, 'bytes': len(mr), 'record_count': len(new[LIST]), 'distinct_paths': len({r['path'] for r in new[LIST]})}), 'astral_security_index_receipt')
        identity = (rid, path, sem, blob(raw))
        t = transition(git, MANIFEST, idx, key, identity, parse, pointer, blob)
        need(t['prior_same_record_registrations'] == i and list(_registrations(old, identity)) == prior_registrations, 'astral_security_prior_registration_history')
        prior_registrations.append((identity, 'verified'))
        need(list(_registrations(new, identity)) == prior_registrations, 'astral_security_unexpected_registration')
        with tempfile.TemporaryDirectory() as d:
            q = Path(d)
            for n in ('ingestion_gate.py', 'connector_preflight.py'):
                (q/n).write_bytes(git.read('tools/ingestion/'+n))
            for n in ('baseline.yml', 'candidate.yml', 'plan.json'):
                (q/n).write_bytes(a['journal/'+n])
            def gate(*args):
                return load(subprocess.check_output([sys.executable, str(q/'ingestion_gate.py'), *map(str,args)]))
            need(exact(gate('prepare', q/'baseline.yml', q/'candidate.yml', path, SOURCE, SOURCE_SHA), plan), 'astral_security_prepare_recheck')
            need(exact(gate('confirm', q/'plan.json', q/'candidate.yml', sem, blob(raw)), confirm), 'astral_security_confirm_recheck')
        history.append({'semantic_commit': sem, 'semantic_blob': blob(raw), 'index_commit': idx, 'index_blob': blob(mr), 'index_pointer': key, 'index_parent': ip, 'prior_blob': blob(prior), 'prewrite_sha256': pre_sha, 'confirmed_sha256': post_sha, 'baseline_sha256': sha(base), 'candidate_sha256': sha(raw), 'review_sha256': sha(a['review.json']), 'original_index_snapshot_archived': True, 'present_day_prepare_rechecked': True, 'present_day_confirm_rechecked': True})
        prior = raw
    need(prior == git.read(path) and list(_registrations(live, prior_registrations[-1][0])) == prior_registrations, 'astral_security_live_chain_changed')
    return {'status': 'consistent_original_astral_security_chain', 'path': path, 'revisions': history, 'blockers': ['independent_historical_custody_and_editorial_attestation_required', 'full_original_derived_inventory_required', 'damaged_printed_p88_unresolved'] if path != SKILLS else ['independent_historical_custody_and_editorial_attestation_required', 'full_original_derived_inventory_required'], 'legacy_predecessor_accepted': False, 'formal_acceptance': False, 'global_pages_advanced': 0}
