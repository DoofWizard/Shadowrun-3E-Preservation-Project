"""Read-only acceptance of the observed four-version FASA7125 framework chain.

Original ZIPs and independent custody/review attestation are separate inputs.
No historical receipt or source-wide verdict is issued by this module.
"""
import io
import json
import stat
import zipfile
import subprocess
import sys
import tempfile
from pathlib import Path

from archive_adapter import blob, sha, load_json, read_archive, require
from corporate_download_binding import SOURCE as SOURCE_IDENTITY
from corporate_download_index_receipts import (
    MANIFEST, PATH, RECORD, SOURCE, SOURCE_SHA, adapt, KEYS,
)

LAYOUT = 'cd-framework-chain/v1'
PROVENANCE = 'framework_original_provenance_correction_2026_11_29'
CHAIN = (PROVENANCE, 'framework_chapter_campaign_conditions_2026_11_29',
         'framework_introduction_and_governance_correction_2026_11_29',
         'framework_qualifier_correction_2026_11_29')
PRE = ('baseline.yml', 'candidate.yml', 'plan.json', 'source-review.json')
POST = PRE + ('confirmation.json', 'indexed-manifest.yml', 'index-readback.json')


def exact(a, b):
    return json.dumps(a, sort_keys=True, ensure_ascii=False, allow_nan=False) == json.dumps(b, sort_keys=True, ensure_ascii=False, allow_nan=False)


def parent(git, commit):
    git.commit(commit)
    nodes = git.run('rev-list', '--parents', '-n', '1', commit).decode().split()
    require(len(nodes) == 2, 'cd_chain_single_parent_required')
    return nodes[1]


def registrations(doc):
    """Detect any root or nested registration matching either identity.

    Unknown aliases or extra revisions are not silently ignored.
    """
    out = {}
    def walk(node, pointer, ancestors):
        if not isinstance(node, (dict, list)):
            return
        require(id(node) not in ancestors, 'cd_chain_cyclic_manifest')
        ancestors = ancestors | {id(node)}
        if isinstance(node, dict):
            if any(node.get(k) == RECORD for k in ('record', 'record_id', 'id')) or any(node.get(k) == PATH for k in ('path', 'record_path')):
                require(len(pointer) == 1 and pointer[0] in CHAIN and node.get('record') == RECORD and node.get('path') == PATH,
                        'cd_chain_unknown_registration')
                out[pointer[0]] = node
            children = node.items()
        else:
            children = enumerate(node)
        for key, value in children:
            walk(value, pointer + (key,), ancestors)
    walk(doc, (), frozenset())
    return out


def check_transition(before, after, key, live, prior):
    require(set(registrations(before)) == set(prior), 'cd_chain_predecessor_registration_set')
    require(set(registrations(after)) == set(prior) | {key}, 'cd_chain_successor_registration_set')
    require(key not in before and set(after) == set(before) | {key} and
            exact(before, {k: v for k, v in after.items() if k != key}), 'cd_chain_not_append_only')
    require(all(exact(before[k], live[k]) for k in prior) and exact(after[key], live[key]),
            'cd_chain_registration_changed')


def first_receipt(receipt, snapshot, confirm, entry, raw):
    # Exact original provenance-only registration lacks the later groups key.
    expected = {'source', 'source_pdf_sha256', 'exact_verified_input_manifest_blob', 'actual_verify_source',
                'record', 'path', 'printed', 'pdf', 'prior_blob', 'semantic_commit', 'semantic_blob',
                'candidate_sha256', 'immutable_sha256', 'prewrite_archive_sha256', 'confirmation',
                'disposition', 'new_global_contiguous_pages'}
    require(set(entry) == expected and entry['printed'] == [5, 30] and entry['pdf'] == [6, 33],
            'cd_chain_original_provenance_registration_shape')
    require(set(receipt) == KEYS and receipt['actual_readback_exact'] is True and
            type(receipt['semantic_readback_bytes']) is int and type(receipt['index_readback_bytes']) is int and
            receipt['semantic_readback_bytes'] == len(raw) and receipt['index_readback_bytes'] == len(snapshot) and
            receipt['semantic_commit'] == confirm['commit_sha'] and receipt['semantic_blob'] == blob(raw) and
            receipt['index_blob'] == blob(snapshot) and receipt['index_sha256'] == sha(snapshot),
            'cd_chain_original_provenance_receipt_mismatch')


def root_archive(raw, names):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members = z.infolist()
        require(len(members) == len(names) and {x.filename for x in members} == set(names) and
                all(not x.is_dir() and stat.S_IFMT(x.external_attr >> 16) in (0, stat.S_IFREG) for x in members),
                'cd_chain_original_archive_members')
    return read_archive(raw, sha(raw), names)


def verify_chain(git, source, revisions, parse, artifact):
    """Actual historical byte/ancestry/gate diagnostics, NOT custody or acceptance."""
    require(all(type(source.get(k)) is type(v) and source.get(k) == v for k, v in SOURCE_IDENTITY.items()),
            'cd_chain_source_identity_mismatch')
    require(isinstance(revisions, list) and len(revisions) == len(CHAIN), 'cd_chain_all_four_original_revisions_required')
    require(git.run('rev-parse', '--is-shallow-repository').strip() == b'false', 'cd_chain_full_history_required')
    live = parse(git.read(MANIFEST))
    require(set(registrations(live)) == set(CHAIN), 'cd_chain_live_registration_set')
    for k, v in {'id': SOURCE, 'source_pdf_sha256': SOURCE_SHA, 'edition': 'SR3', 'publisher': 'FASA', 'catalog_number': 'FASA7125', 'physical_pdf_pages': 151}.items():
        require(type(live.get(k)) is type(v) and live[k] == v, 'cd_chain_live_source_identity')
    history = []
    with tempfile.TemporaryDirectory() as d:
        t = Path(d)
        for name in ('ingestion_gate.py', 'connector_preflight.py'):
            (t/name).write_bytes(git.read('tools/ingestion/'+name))
        for key, revision in zip(CHAIN, revisions):
            require(set(revision) == {'registration_key', 'prewrite_archive', 'confirmed_archive'} and revision['registration_key'] == key,
                    'cd_chain_order_or_revision_shape')
            pre, post = artifact(revision['prewrite_archive']), artifact(revision['confirmed_archive'])
            a, b = root_archive(pre, PRE), root_archive(post, POST)
            require(all(a[n] == b[n] for n in PRE), 'cd_chain_prewrite_changed')
            plan, confirm, receipt = (load_json(b[n]) for n in ('plan.json', 'confirmation.json', 'index-readback.json'))
            review = load_json(a['source-review.json'])
            raw, baseline, snapshot = a['candidate.yml'], a['baseline.yml'], b['indexed-manifest.yml']
            rec = parse(raw)
            expected_plan = {'protocol': 'sr3-gate/v1', 'status': 'preflighted', 'record_id': RECORD, 'path': PATH,
                             'source': SOURCE, 'pdf_sha256': SOURCE_SHA, 'printed_pages': '5-30', 'pdf_pages': '6-33',
                             'candidate_sha256': sha(raw), 'expected_blob_sha': blob(raw)}
            require(all(plan.get(k) == v for k,v in expected_plan.items()) and
                    exact(confirm, {**plan, 'status': 'verified', 'commit_sha': confirm['commit_sha'], 'readback_blob_sha': blob(raw)}), 'cd_chain_original_gate_receipt_mismatch')
            require(rec['id'] == RECORD and rec['source'] == SOURCE and rec['edition_scope'] == 'SR3' and
                    rec['content_class'] == ['campaign_guidance'] and rec['printed_pages'] == '5-30' and rec['pdf_pages'] == '6-33',
                    'cd_chain_record_identity_mismatch')
            sem, idx = confirm['commit_sha'], receipt['index_commit']
            git.changed(PATH, sem)
            git.changed(MANIFEST, idx)
            sp, ip = parent(git, sem), parent(git, idx)
            git.ancestor(sem, ip)
            git.ancestor(idx, git.head)
            # A semantic commit and its index may have unrelated commits in between.
            # No intervening edit of this record or the manifest is permitted.
            require(git.run('rev-list', '--full-history', f'{sem}..{ip}', '--', PATH, MANIFEST).strip() == b'',
                    'cd_chain_intervening_source_change')
            require(git.read(PATH, sem) == raw and git.read(PATH, ip) == raw and git.read(PATH, idx) == raw and
                    git.read(MANIFEST, idx) == snapshot, 'cd_chain_original_git_bytes_mismatch')
            before, after = parse(git.read(MANIFEST, ip)), parse(snapshot)
            entry = after[key]
            check_transition(before, after, key, live, [v['registration_key'] for v in history])
            original_before = git.read(PATH, sp)
            expected = {'source': SOURCE, 'source_pdf_sha256': SOURCE_SHA, 'actual_verify_source': 'source_pdf_hash_verified',
                        'record': RECORD, 'path': PATH, 'prior_blob': blob(original_before),
                        'semantic_commit': sem, 'semantic_blob': blob(raw), 'candidate_sha256': sha(raw),
                        'immutable_sha256': plan['immutable_sha256'], 'prewrite_archive_sha256': sha(pre),
                        'confirmation': 'verified', 'new_global_contiguous_pages': 0,
                        'exact_verified_input_manifest_blob': blob(git.read(MANIFEST, sp))}
            require(all(k in entry and exact(entry[k], v) for k,v in expected.items()), 'cd_chain_registration_evidence_mismatch')
            require(review['source_sha256'] == SOURCE_SHA and
                    review.get('actual_verify_source', review.get('source_verification')) == 'source_pdf_hash_verified' and
                    review.get('prior_blob', review.get('old_record_blob')) == blob(original_before) and
                    review.get('exact_verified_input_manifest_blob', review.get('verified_manifest_blob')) == entry['exact_verified_input_manifest_blob'],
                    'cd_chain_original_review_pins_mismatch')
            if key == PROVENANCE:
                first_receipt(receipt, snapshot, confirm, entry, raw)
            else:
                adapt(receipt, snapshot, MANIFEST, confirm, parse=parse, semantic_bytes=raw)
            if history:
                prev = history[-1]
                git.ancestor(prev['index_commit'], sp)
                require(blob(original_before) == prev['semantic_blob'] and
                        git.run('rev-list', '--full-history', f"{prev['semantic_commit']}..{sp}", '--', PATH).strip() == b'',
                        'cd_chain_predecessor_link_mismatch')
            for n in ('baseline.yml','candidate.yml','plan.json'):
                (t/n).write_bytes(a[n])
            def call(*args):
                return load_json(subprocess.check_output([sys.executable, str(t/'ingestion_gate.py'), *map(str,args)]))
            require(exact(call('prepare', t/'baseline.yml', t/'candidate.yml', PATH, SOURCE, SOURCE_SHA), plan) and
                    exact(call('confirm', t/'plan.json', t/'candidate.yml', sem, blob(raw)), confirm),
                    'cd_chain_present_day_gate_recheck_failed')
            history.append(dict(registration_key=key, semantic_commit=sem, semantic_blob=blob(raw), semantic_parent=sp,
                                index_commit=idx, index_blob=blob(snapshot), index_parent=ip,
                                baseline_sha256=sha(baseline), candidate_sha256=sha(raw), immutable_sha256=plan['immutable_sha256'],
                                prewrite_sha256=sha(pre), confirmed_sha256=sha(post), original_review_sha256=sha(a['source-review.json'])))
    require(git.read(PATH) == raw and git.run('rev-list', '--full-history', f"{history[-1]['semantic_commit']}..{git.head}", '--', PATH).strip() == b'',
            'cd_chain_current_record_changed')
    return rec, {'status': 'consistent_original_chain_bytes', 'layout': LAYOUT, 'revisions': history,
                 'present_day_prepare_rechecked': True, 'present_day_confirm_rechecked': True,
                 'formal_acceptance': False, 'global_pages_advanced': 0}


def verify_attestation(att, history, inventory_reviewer, custodian):
    expected = {'protocol': 'sr3-cd-framework-chain-review/v1', 'source': SOURCE, 'source_sha256': SOURCE_SHA,
                'edition': 'SR3', 'catalog': 'FASA7125', 'publisher': 'FASA', 'path': PATH, 'record_id': RECORD,
                'revisions': history, 'baseline_reviewed_independently': True, 'candidate_reviewed_independently': True,
                'nested_text_reviewed': True, 'historical_custody_and_chronology_reviewed': True,
                'all_changed_fields_reviewed': True, 'same_edition_confirmed': True, 'current_controls': True}
    require(all(k in att and exact(att[k], v) for k,v in expected.items()) and
            isinstance(att.get('reviewer'), str) and att['reviewer'].strip() and att['reviewer'] not in (inventory_reviewer, custodian) and
            isinstance(att.get('original_review_locator'), str) and att['original_review_locator'].strip(),
            'cd_chain_independent_custody_and_successor_review_required')


def bind_chain(git, source, path, transaction, inventory_reviewer, custodian, parse, artifact):
    require(path == PATH and transaction.get('layout') == LAYOUT, 'cd_chain_layout_or_path_mismatch')
    require('independent_attestation' in transaction, 'cd_chain_independent_custody_and_successor_review_required')
    att = load_json(artifact(transaction['independent_attestation']))
    rec, diagnostic = verify_chain(git, source, transaction['revisions'], parse, artifact)
    verify_attestation(att, diagnostic['revisions'], inventory_reviewer, custodian)
    diagnostic['status'] = 'consistent_independently_bound_chain'
    return rec, diagnostic
