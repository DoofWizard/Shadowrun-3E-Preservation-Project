"""Bind the four observed first indexed MitS elemental corrections.

This is deliberately restricted to the four immutable original correction
histories.  A legacy file is not an accepted transaction.  No prior or future
revision is certified by this adapter, and independent custody, source review
and the full original-derived field inventory remain mandatory.
"""
import re
import tempfile
from pathlib import Path

from index_transition import verify as verify_transition, _registrations
from mits_compact_receipt import (SOURCE, SOURCE_SHA, MANIFEST, PRE, POST,
                                  archive, blob, exact, inspect, load, need,
                                  parse, sha)

LAYOUT = 'mits-elemental-compact/v1'
IDENTITY = {'id': SOURCE, 'sha256': SOURCE_SHA, 'manifest': MANIFEST,
            'catalog': 'FASA7907', 'publisher': 'FASA Corporation',
            'edition': 'SR3', 'physical_pages': 178}
# Immutable, observed path histories; never use a caller-selected predecessor.
HISTORY = {
    'gnome': ('e2b6484d9028d8e33786a76fb53def1665b541df', '6c779f235a59a38760c3a46762cfa126286cc969', 'db1b7a9239432b8f16c078eeea9a0d0827b45cc8'),
    'salamander': ('b7e2d24d85627a3bf98a2cf43d55de72450e637d', 'ebdfabef20ceb1b050804a9407327fcf030444c4', '053e9e53c0b782bedd5e1ec135ad6473c95ed53c'),
    'sylph': ('ff258b34660e9d0a53760cb440d62dafe4d8c485', '886796c40dc300bb222b7317ca2f42db795a30a6', '983138896e4ee3426c2aa4b01823d2210102fa41'),
    'undine': ('27f8d04a23701c43e924cc1417b80be96f35ff63', 'cdb32245dd0b33d3dd942887cb1dc395b86ad4b2', '3dff1e18d2a5a355843ffdd18a6fb4fbfa2a4c82'),
}
PATHS = {f'entities/spirits/element-{n}.yml': n for n in HISTORY}
LIST = 'verified_source_specific_rule_sections'


def scope(source, path):
    return (isinstance(source, dict) and isinstance(path, str) and path in PATHS
            and all(k in source and exact(source[k], v) for k, v in IDENTITY.items()))


def parent(git, ref):
    git.commit(ref)
    parents = git.run('rev-list', '--parents', '-n', '1', ref).decode().split()
    need(len(parents) == 2 and parents[0] == ref, 'mits_element_single_parent_required')
    return parents[1]


def pointer(manifest, p):
    need(isinstance(p, str) and re.fullmatch('/' + LIST + '/(0|[1-9][0-9]*)', p),
         'mits_element_registration_pointer')
    return manifest[LIST][int(p.rsplit('/', 1)[1])]


def append_only(before, after, p):
    """Historical registration must be one appended row, not unrelated edits."""
    old = before[LIST]
    new = after[LIST]
    need(isinstance(old, list) and isinstance(new, list) and
         p == '/' + LIST + '/' + str(len(old)) and len(new) == len(old) + 1 and
         exact(old, new[:-1]) and exact(before, {**after, LIST: new[:-1]}),
         'mits_element_index_not_single_append')


def verify_history(git, source, path, transaction, artifact):
    need(scope(source, path) and transaction.get('layout') == LAYOUT,
         'mits_element_layout_or_source_mismatch')
    n = PATHS[path]
    predecessor, semantic, index = HISTORY[n]
    need(git.run('rev-parse', '--is-shallow-repository').strip() == b'false',
         'mits_element_full_history_required')
    git.changed(path, predecessor)
    git.changed(path, semantic)
    git.changed(MANIFEST, index)
    git.ancestor(predecessor, semantic)
    git.ancestor(semantic, index)
    git.ancestor(index, git.head)
    # Only these observed two exact versions are in scope.  Reject later
    # edits, even a same-byte revert, rather than silently accepting a chain.
    actual = git.run('rev-list', '--full-history', git.head, '--', path).decode().split()
    need(actual == [semantic, predecessor], 'mits_element_unreviewed_path_revision')
    semantic_parent, index_parent = parent(git, semantic), parent(git, index)
    need(index_parent == semantic, 'mits_element_index_not_direct_successor')
    prior = git.read(path, semantic_parent)
    need(prior == git.read(path, predecessor), 'mits_element_predecessor_bytes_changed')
    pre = artifact(transaction['prewrite_archive'])
    post = artifact(transaction['confirmed_archive'])
    pre_sha = transaction['prewrite_archive']['sha256']
    post_sha = transaction['confirmed_archive']['sha256']
    a = archive(pre, pre_sha, PRE)
    b = archive(post, post_sha, POST)
    raw = a['candidate.yml']
    indexed = git.read(MANIFEST, index)
    previous_manifest = git.read(MANIFEST, index_parent)
    live = git.read(MANIFEST)
    need(raw == git.read(path, semantic) == git.read(path) and
         b['manifest-proposal.yml'] == indexed,
         'mits_element_exact_historical_and_live_bytes_required')
    record = parse(raw)
    prior_record = parse(prior)
    rid = 'entity.spirit.element-' + n
    need(record['id'] == prior_record['id'] == rid and
         record['source'] == prior_record['effective']['source'] == SOURCE and
         any(s['source'] == SOURCE and s['pages'] == '105-106' for s in prior_record['sources']) and
         record['content_class'] == ['rule_exact'] and record['edition_scope'] == 'SR3' and
         record['printed_pages'] == ('105-106' if n == 'gnome' else '106') and
         record['pdf_pages'] == ('106-107' if n == 'gnome' else '107'),
         'mits_element_record_scope_mismatch')
    pins = {'semantic_commit': semantic, 'semantic_blob': blob(raw), 'live_blob': blob(raw),
            'index_commit': index, 'index_blob': blob(indexed),
            'parent_manifest_blob': blob(previous_manifest), 'prior_record_blob': blob(prior)}
    with tempfile.TemporaryDirectory() as d:
        t = Path(d)
        for script in ('ingestion_gate.py', 'connector_preflight.py'):
            (t/script).write_bytes(git.read('tools/ingestion/' + script))
        diagnostic = inspect(pre, post, pre_sha, post_sha, t/'ingestion_gate.py', pins, live)
    need(diagnostic['journal_consistency'] == 'consistent_compact_stored_evidence' and
         diagnostic['path'] == path and diagnostic['present_day_prepare_rechecked'] is True and
         diagnostic['present_day_confirm_rechecked'] is True,
         'mits_element_original_gate_recheck_failed')
    identity = (rid, path, semantic, blob(raw))
    transition = verify_transition(git, MANIFEST, index, diagnostic['historical_pointer'],
                                   identity, parse, pointer, blob)
    old_manifest, new_manifest, live_manifest = map(parse, (previous_manifest, indexed, live))
    append_only(old_manifest, new_manifest, diagnostic['historical_pointer'])
    need(transition['prior_same_record_registrations'] == 0 and
         list(_registrations(live_manifest, identity)) == [(identity, 'verified')],
         'mits_element_prior_or_duplicate_registration_requires_separate_adjudication')
    # The pinned original import is legacy, not a recovered gate transaction.
    # Inspect actual historical manifest changes that name either exact ID or
    # path; these four observed histories must have only the one registration.
    # Full path/ID history and the immutable commits, not a name-only lookup,
    # are required.  Later source revisions are explicitly unsupported.
    pattern = re.escape(path) + '|' + re.escape(rid)
    hits = git.run('log', '--full-history', '--format=%H', '-G', pattern,
                   git.head, '--', MANIFEST).decode().split()
    need(hits == [index], 'mits_element_other_historical_registration_or_reference')
    history = {'path': path, 'record_id': rid, 'predecessor_commit': predecessor,
               'predecessor_blob': blob(prior), 'semantic_parent': semantic_parent,
               'semantic_commit': semantic, 'semantic_blob': blob(raw),
               'index_commit': index, 'index_parent': index_parent,
               'index_blob': blob(indexed), 'parent_manifest_blob': blob(previous_manifest),
               'historical_pointer': diagnostic['historical_pointer'],
               'baseline_sha256': sha(a['baseline.yml']), 'candidate_sha256': sha(raw),
               'original_review_sha256': sha(a['review.json']),
               'prewrite_sha256': pre_sha, 'confirmed_sha256': post_sha}
    return record, {'status': 'consistent_original_elemental_history', 'layout': LAYOUT,
                    'history': history, 'transition': transition,
                    'present_day_prepare_rechecked': True, 'present_day_confirm_rechecked': True,
                    'legacy_predecessor_accepted': False, 'formal_acceptance': False,
                    'global_pages_advanced': 0}


def verify_attestation(att, history, inventory_reviewer, custodian):
    expected = {'protocol': 'sr3-mits-elemental-compact-review/v1', 'source': SOURCE,
                'source_sha256': SOURCE_SHA, 'edition': 'SR3', 'catalog': 'FASA7907',
                'publisher': 'FASA Corporation', 'history': history,
                'baseline_reviewed_independently': True, 'candidate_reviewed_independently': True,
                'nested_text_reviewed': True, 'all_changed_fields_reviewed': True,
                'historical_custody_and_chronology_reviewed': True,
                'legacy_predecessor_scope_reviewed': True, 'legacy_predecessor_not_certified': True,
                'same_edition_confirmed': True, 'current_controls': True}
    need(isinstance(att, dict) and all(k in att and exact(att[k], v) for k, v in expected.items()) and
         isinstance(att.get('reviewer'), str) and att['reviewer'].strip() and
         att['reviewer'].strip().casefold() not in (inventory_reviewer.strip().casefold(), custodian.strip().casefold()) and
         isinstance(att.get('original_review_locator'), str) and att['original_review_locator'].strip(),
         'mits_element_independent_custody_and_predecessor_review_required')


def bind(git, source, path, transaction, inventory_reviewer, custodian, artifact):
    need('independent_attestation' in transaction,
         'mits_element_independent_custody_and_predecessor_review_required')
    att = load(artifact(transaction['independent_attestation']))
    record, diagnostic = verify_history(git, source, path, transaction, artifact)
    verify_attestation(att, diagnostic['history'], inventory_reviewer, custodian)
    diagnostic['status'] = 'consistent_independently_bound_elemental_history'
    return record, diagnostic
