#!/usr/bin/env python3
"""Read-only, all-at-once prerequisite triage for expanded SR3 acceptance.

This is NOT an acceptance gate, historical receipt issuer, original-image
review, or authorization to change source/edition/Denver status. Its results
are leads to be checked by the independent validator and source reviewers.
"""
import argparse
import base64
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from binding_schema import substantive_pointer
from corporate_duplicate_folios import validate as cd_validate_duplicates
from r3r_remote_sheet import (location as remote_sheet_location, inventory as remote_sheet_inventory,
    core_binding as remote_sheet_core_binding, monitor_binding as remote_sheet_monitor_binding,
    monitor_comparison as remote_sheet_monitor_comparison)
from r3r_vehicle_sheet import inventory as vehicle_sheet_inventory, core_binding as vehicle_sheet_core_binding
from r3r_vehicle_threshold_receipt import binding_matches as vehicle_threshold_binding
from r3r_worksheet_literal_receipt import binding_matches as worksheet_literal_binding
from validator import r3r_sheet_location, r3r_sheet_review, R3R_SHEET_PATH
from mits_magical_power_reference import comparison_matches as mits_power_reference

PROTOCOL = 'sr3-expanded-acceptance/v1'
HEX64 = re.compile(r'[a-f0-9]{64}\Z')
SPLIT = 'split_archive/v1'
CLASSES = {'rule_exact', 'rule_procedure', 'equipment_stat', 'character_option', 'campaign_guidance'}
KINDS = {'rule', 'row', 'condition', 'exception', 'example', 'procedure'}
LINEAGES = {'sr3_effective', 'sr3_optional', 'sr2_unsuperseded', 'sr2_superseded', 'preserved_variant'}


def unique_pairs(items):
    value = {}
    for key, entry in items:
        if not isinstance(key, str) or key in value:
            raise ValueError('duplicate_or_invalid_json_key')
        value[key] = entry
    return value


def load_pinned(path, expected_sha):
    raw = Path(path).read_bytes()
    if not HEX64.fullmatch(expected_sha) or hashlib.sha256(raw).hexdigest() != expected_sha:
        raise ValueError('independent_input_pin_mismatch:' + str(path))
    return json.loads(raw, object_pairs_hook=unique_pairs)


def scan(review, bindings, evidence):
    errors = []
    def add(category, subject, code):
        item = {'category': category, 'subject': str(subject), 'code': code}
        if item not in errors:
            errors.append(item)
    if not isinstance(review, dict) or review.get('protocol') != PROTOCOL:
        add('inventory', 'source', 'original_derived_review_inventory_missing_or_wrong_protocol')
        review = review if isinstance(review, dict) else {}
    if not isinstance(bindings, dict):
        add('binding', 'source', 'field_bindings_missing'); bindings = {}
    if not isinstance(evidence, dict) or evidence.get('protocol') != PROTOCOL:
        add('receipt', 'source', 'historical_evidence_bundle_missing_or_wrong_protocol')
        evidence = evidence if isinstance(evidence, dict) else {}
    if not review.get('reviewer') or not evidence.get('custodian') or review.get('reviewer') == evidence.get('custodian'):
        add('independence', 'source', 'independent_reviewer_and_custodian_required')
    source = review.get('source', {})
    if not isinstance(source, dict) or not all(source.get(k) for k in ('id','sha256','manifest','catalog','publisher','edition','physical_pages')):
        add('source', 'source', 'original_source_identity_or_pdf_pin_missing')
        source = source if isinstance(source, dict) else {}
    if source.get('edition') not in ('SR2','SR3') or not isinstance(source.get('sha256'),str) or not HEX64.fullmatch(source['sha256']):
        add('source', 'source', 'invalid_source_edition_or_pdf_hash')
    unresolved = review.get('unresolved_fields', None)
    if unresolved is None:
        add('inventory', 'source', 'explicit_unresolved_field_list_missing')
    elif unresolved:
        for item in unresolved:
            add('original_rule', str(item), 'unresolved_original_field')
    fields = {}
    field_pages = {}
    pages = review.get('pages', None)
    if not isinstance(pages, list) or not pages:
        add('inventory', 'source', 'finite_original_page_inventory_missing')
        pages = []
    expected_count = source.get('physical_pages')
    observed = [p.get('pdf') for p in pages if isinstance(p, dict)]
    if type(expected_count) is not int or observed != list(range(1, expected_count+1)):
        add('inventory', 'source', 'physical_page_coverage_unproven')
    duplicate_pages = set()
    try:
        duplicate_pages = cd_validate_duplicates(source, pages, structural_only=True)
    except (ValueError, TypeError, KeyError) as exc:
        add('inventory', 'duplicate scans', str(exc))
    printed = set()
    if not isinstance(review.get('unrepresented_printed'), list):
        add('inventory', 'source', 'unrepresented_printed_folios_list_missing')
    unrepresented = set()
    for item in review.get('unrepresented_printed', []):
        if not isinstance(item, dict) or type(item.get('printed')) is not int or not item.get('reason') or not item.get('authority') or item.get('no_page_credit') is not True or item.get('disposition') not in ('accepted_scan_omission','original_folio_not_present'):
            add('inventory', 'unrepresented', 'unverified_or_unauthorized_printed_gap')
            continue
        if item['printed'] in unrepresented:
            add('inventory', item['printed'], 'duplicate_unrepresented_printed_folio')
        unrepresented.add(item['printed'])
    for page in pages:
        if not isinstance(page, dict):
            add('inventory', 'page', 'invalid_page_entry'); continue
        n = page.get('pdf')
        if type(n) is int and n in duplicate_pages:
            continue  # structural check only; production CLI proves actual raster pins
        if not page.get('image_review') or not page.get('heading'):
            add('original_review', 'PDF '+str(n), 'original_page_image_heading_review_missing')
        folio = page.get('printed')
        if folio is not None:
            if type(folio) is not int or folio <= 0 or folio in printed:
                add('inventory', 'PDF '+str(n), 'duplicate_or_invalid_printed_folio')
            printed.add(folio)
        ff = page.get('fields')
        if not isinstance(ff, list):
            add('inventory', 'PDF '+str(n), 'original_field_inventory_missing'); continue
        if r3r_sheet_location(source, page) and not r3r_sheet_review(source, page):
            add('inventory', 'PDF '+str(n), 'r3r_sheet_exact_unnumbered_review_required')
        if r3r_sheet_location(source, page) and not vehicle_sheet_inventory(source, page):
            add('inventory', 'PDF '+str(n), 'r3r_vehicle_sheet_complete_inventory_required')
        if remote_sheet_location(source, page) and not remote_sheet_inventory(source, page):
            add('inventory', 'PDF '+str(n), 'r3r_remote_sheet_complete_inventory_required')
        if page.get('disposition') == 'mechanical' and folio is None and not (r3r_sheet_review(source, page) or remote_sheet_inventory(source, page)):
            add('inventory', 'PDF '+str(n), 'unsupported_unnumbered_mechanics')
        if page.get('disposition') == 'mechanical' and not ff:
            add('inventory', 'PDF '+str(n), 'mechanical_page_has_no_original_derived_fields')
        if page.get('disposition') not in ('mechanical','zero_rules','owner_omission'):
            add('inventory', 'PDF '+str(n), 'unclassified_original_page')
        elif page['disposition'] != 'mechanical':
            if ff or not page.get('reason'):
                add('inventory', 'PDF '+str(n), 'no_rule_page_not_justified')
            if page['disposition'] == 'owner_omission' and (not page.get('owner_authority') or page.get('no_page_credit') is not True):
                add('inventory', 'PDF '+str(n), 'omission_lacks_owner_authority')
        for f in ff:
            if not isinstance(f, dict) or not isinstance(f.get('id'), str) or not f['id']:
                add('inventory', 'PDF '+str(n), 'invalid_rule_field'); continue
            fid = f['id']
            if fid in fields:
                add('inventory', fid, 'duplicate_original_rule_obligation')
            fields[fid] = f
            field_pages[fid] = page
            if not f.get('heading') or f.get('lineage') not in LINEAGES or f.get('class') not in CLASSES or f.get('kind') not in KINDS or f.get('value') in (None,'',[],{}):
                add('original_rule', fid, 'incomplete_field_or_lineage')
            if f.get('lineage', '').startswith('sr2') and (not f.get('precedence_review') or (f['lineage']=='sr2_superseded' and not f.get('named_successor'))):
                add('equivalence', fid, 'sr2_precedence_or_named_successor_unresolved')
            if (source.get('edition') == 'SR2' and f.get('lineage', '').startswith('sr3')) or (source.get('edition') == 'SR3' and f.get('lineage', '').startswith('sr2')):
                add('equivalence', fid, 'field_lineage_mismatches_original_edition')
    expected = review.get('expected_printed_folios')
    if not isinstance(expected,list) or expected != sorted(printed | unrepresented) or printed & unrepresented:
        add('inventory', 'source', 'expected_printed_folios_not_reconciled')
    contradictions = review.get('contradictions')
    if not isinstance(contradictions,list):
        add('equivalence', 'source', 'explicit_contradiction_inventory_missing')
    else:
        listed = set()
        for conflict in contradictions:
            ids = conflict.get('fields',[]) if isinstance(conflict,dict) else []
            if not isinstance(ids,list) or len(set(ids)) < 2 or not set(ids).issubset(fields) or not isinstance(conflict,dict) or conflict.get('disposition') != 'preserve_distinct_variants' or not conflict.get('reason'):
                add('equivalence', str(ids), 'unreviewed_or_collapsed_contradiction')
            else:
                listed.update(ids)
        if listed != {k for k,v in fields.items() if v.get('lineage')=='preserved_variant'}:
            add('equivalence', 'source', 'unmapped_preserved_variant')
    for f in sorted(set(fields) - set(bindings)):
        add('binding', f, 'original_rule_has_no_canonical_binding')
    for f in sorted(set(bindings) - set(fields)):
        add('binding', f, 'binding_not_justified_by_original_source')
    transactions = evidence.get('transactions')
    if not isinstance(transactions, dict):
        add('receipt', 'source', 'transaction_inventory_missing'); transactions = {}
    checked_cd_chains = set()
    checked_cd_contracts = set()
    checked_cd_equipment = set()
    checked_cd_ratings = set()
    checked_mits_elements = set()
    checked_mits_spirits = set()
    checked_mits_initiation = set()
    for fid in sorted(set(fields) & set(bindings)):
        b = bindings[fid]
        if not isinstance(b, dict):
            add('binding', fid, 'invalid_canonical_binding'); continue
        path, pointer = b.get('path'), b.get('pointer')
        if not substantive_pointer(b, fields[fid], source, field_pages[fid]):
            add('binding', fid, 'substantive_canonical_path_and_pointer_required'); continue
        mode = b.get('mode', 'source_local')
        if field_pages[fid].get('printed') is None and not ((mode == 'source_local' and path == R3R_SHEET_PATH) or remote_sheet_core_binding(source, field_pages[fid], fields[fid], b) or remote_sheet_monitor_binding(source, field_pages[fid], fields[fid], b) or vehicle_sheet_core_binding(source, field_pages[fid], fields[fid], b) or vehicle_threshold_binding(source, field_pages[fid], fields[fid], b) or worksheet_literal_binding(source, field_pages[fid], fields[fid], b)):
            add('binding', fid, 'unnumbered_binding_requires_supported_source_local_path'); continue
        if mode == 'sr3-accepted-core-equivalence/v1':
            core = evidence.get('accepted_core_equivalence')
            if not isinstance(core, dict) or core.get('protocol') != mode or not core.get('receipt_commit') or not core.get('receipt_blob'):
                add('equivalence', fid, 'accepted_core_receipt_proof_missing')
            if not b.get('core_obligation'):
                add('equivalence', fid, 'accepted_core_obligation_missing')
            if not isinstance(core, dict) or not isinstance(core.get('comparisons'), dict) or fid not in core['comparisons']:
                add('equivalence', fid, 'independent_original_page_comparison_missing')
            # A core reference uses the actual accepted FASA7001 receipt, not
            # an invented historical Companion transaction. The independent
            # expanded validator must verify this evidence at pinned Git HEAD.
            continue
        if mode != 'source_local':
            add('equivalence', fid, 'external_equivalence_requires_own_reviewed_lineage_and_accepted_target_proof')
            continue
        if 'same_source_reference' in b:
            comparisons = evidence.get('same_source_reference_comparisons', {})
            paired_fields = {k: (v, field_pages[k]) for k, v in fields.items()}
            if not isinstance(comparisons, dict) or not mits_power_reference(source, fid, paired_fields, bindings, comparisons.get(fid), review.get('reviewer'), evidence.get('custodian')):
                add('equivalence', fid, 'same_source_reference_proof_required')
        if remote_sheet_monitor_binding(source, field_pages[fid], fields[fid], b):
            comparisons = evidence.get('worksheet_cross_page_comparisons', {})
            if not isinstance(comparisons, dict) or not remote_sheet_monitor_comparison(source, fields[fid], comparisons.get(fid), review.get('reviewer'), evidence.get('custodian')):
                add('equivalence', fid, 'r3r_remote_sheet_monitor_cross_page_evidence_required')
        if path not in transactions:
            add('receipt', path, 'no_accepted_transaction_evidence'); continue
        t = transactions[path]
        if not isinstance(t, dict):
            add('receipt', path, 'invalid_transaction_evidence'); continue
        if (vehicle_threshold_binding(source, field_pages[fid], fields[fid], b) or worksheet_literal_binding(source, field_pages[fid], fields[fid], b)) and not t.get('historical_prewrite_archive_artifact'):
            add('receipt', path, 'missing_historical_prewrite_archive_artifact')
        layout = t.get('layout')
        from r3r_chassis_chain import scope as chassis_chain_scope
        if chassis_chain_scope(source,path) and layout != 'r3r-chassis-chain/v1':
            add('receipt',path,'chassis_two_original_revisions_required')
        if layout == SPLIT:
            for k in ('pre_base64','post_base64','pre_sha256','post_sha256','attestation_base64','attestation_sha256'):
                if not t.get(k):
                    add('receipt', path, 'missing_split_archive_' + k)
            for k, digest in (('pre_base64','pre_sha256'),('post_base64','post_sha256'),('attestation_base64','attestation_sha256')):
                if t.get(k) and t.get(digest):
                    try:
                        data = base64.b64decode(t[k], validate=True)
                        if hashlib.sha256(data).hexdigest() != t[digest]:
                            add('receipt', path, 'split_archive_pin_mismatch_' + k)
                    except (ValueError, TypeError):
                        add('receipt', path, 'split_archive_bytes_invalid_' + k)
        elif layout == 'cd-framework-chain/v1':
            if path in checked_cd_chains:
                continue
            checked_cd_chains.add(path)
            from corporate_download_successor import CHAIN, PATH, SOURCE_IDENTITY
            if path != PATH or any(type(source.get(k)) is not type(v) or source.get(k) != v for k,v in SOURCE_IDENTITY.items()):
                add('receipt', path, 'cd_chain_layout_or_source_mismatch')
            def check_chain_artifact(item, label):
                if not isinstance(item, dict) or not all(item.get(k) for k in ('bytes_base64', 'sha256', 'original_locator')):
                    add('receipt', path, label)
                    return
                try:
                    raw = base64.b64decode(item['bytes_base64'], validate=True)
                    if hashlib.sha256(raw).hexdigest() != item['sha256']:
                        add('receipt', path, 'cd_chain_artifact_pin_mismatch:' + label)
                except (ValueError, TypeError):
                    add('receipt', path, 'cd_chain_invalid_artifact_bytes:' + label)
            revisions = t.get('revisions')
            if not isinstance(revisions, list) or len(revisions) != len(CHAIN):
                add('receipt', path, 'cd_chain_all_four_original_revisions_required')
            else:
                for key, revision in zip(CHAIN, revisions):
                    if not isinstance(revision, dict) or revision.get('registration_key') != key:
                        add('receipt', path, 'cd_chain_order_or_revision_shape:' + key)
                    else:
                        for member in ('prewrite_archive', 'confirmed_archive'):
                            check_chain_artifact(revision.get(member), 'cd_chain_missing_' + member + ':' + key)
            check_chain_artifact(t.get('independent_attestation'), 'cd_chain_independent_custody_and_successor_review_required')
        elif layout == 'cd-equipment-chain/v1':
            if path in checked_cd_equipment:
                continue
            checked_cd_equipment.add(path)
            from corporate_equipment_chain import CHAIN, PATH, SOURCE_IDENTITY
            if path != PATH or any(type(source.get(k)) is not type(v) or source.get(k) != v for k,v in SOURCE_IDENTITY.items()):
                add('receipt', path, 'cd_equipment_layout_or_source_mismatch')
            def check_equipment_artifact(item, label):
                if not isinstance(item, dict) or not all(item.get(k) for k in ('bytes_base64', 'sha256', 'original_locator')):
                    add('receipt', path, label)
                    return
                try:
                    raw = base64.b64decode(item['bytes_base64'], validate=True)
                    if hashlib.sha256(raw).hexdigest() != item['sha256']:
                        add('receipt', path, 'cd_equipment_artifact_pin_mismatch:' + label)
                except (ValueError, TypeError):
                    add('receipt', path, 'cd_equipment_invalid_artifact_bytes:' + label)
            revisions = t.get('revisions')
            if not isinstance(revisions, list) or len(revisions) != len(CHAIN):
                add('receipt', path, 'cd_equipment_two_original_revisions_required')
            else:
                for key, rev in zip(CHAIN, revisions):
                    if not isinstance(rev, dict) or set(rev) != {'registration_key', 'prewrite_archive', 'confirmed_archive'} or rev['registration_key'] != key:
                        add('receipt', path, 'cd_equipment_revision_order:' + key)
                    else:
                        for member in ('prewrite_archive', 'confirmed_archive'):
                            check_equipment_artifact(rev.get(member), 'cd_equipment_missing_' + member + ':' + key)
            check_equipment_artifact(t.get('independent_attestation'), 'cd_equipment_independent_custody_required')
        elif layout == 'r3r-chassis-chain/v1':
            from r3r_chassis_chain import PINS, SNAPSHOT_BLOB, scope
            if not scope(source,path):
                add('receipt',path,'chassis_layout_or_source_mismatch')
            def check_chassis_artifact(item, label, pin=None, snapshot=False):
                if not isinstance(item,dict) or not all(item.get(k) for k in ('bytes_base64','sha256','original_locator')):
                    add('receipt',path,label); return
                try:
                    raw=base64.b64decode(item['bytes_base64'],validate=True)
                    if hashlib.sha256(raw).hexdigest()!=item['sha256'] or (pin is not None and item['sha256']!=pin) or (snapshot and hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=SNAPSHOT_BLOB):
                        add('receipt',path,'chassis_artifact_pin_mismatch:'+label)
                except (ValueError,TypeError):
                    add('receipt',path,'chassis_invalid_artifact:'+label)
            items=t.get('original_archives')
            if not isinstance(items,list) or len(items)!=4:
                add('receipt',path,'chassis_four_original_archives_required')
            else:
                for i,(item,pin) in enumerate(zip(items,PINS)):
                    check_chassis_artifact(item,'chassis_original_archive_'+str(i),pin)
            check_chassis_artifact(t.get('original_successor_index_snapshot'),'chassis_original_successor_index_snapshot_required',snapshot=True)
            check_chassis_artifact(t.get('independent_attestation'),'chassis_independent_review_required')
        elif layout == 'cd-ratings-chain/v1':
            if path in checked_cd_ratings:
                continue
            checked_cd_ratings.add(path)
            from corporate_ratings_chain import CHAIN, scope
            if not scope(source, path):
                add('receipt', path, 'ratings_layout_or_source_mismatch')
            def check_ratings_artifact(item, label):
                if not isinstance(item, dict) or not all(item.get(k) for k in ('bytes_base64', 'sha256', 'original_locator')):
                    add('receipt', path, label)
                    return
                try:
                    raw = base64.b64decode(item['bytes_base64'], validate=True)
                    if hashlib.sha256(raw).hexdigest() != item['sha256']:
                        add('receipt', path, 'ratings_chain_artifact_pin_mismatch:' + label)
                except (ValueError, TypeError):
                    add('receipt', path, 'ratings_chain_invalid_artifact_bytes:' + label)
            revisions = t.get('revisions')
            if not isinstance(revisions, list) or len(revisions) != len(CHAIN):
                add('receipt', path, 'ratings_two_original_revisions_required')
            else:
                for key, rev in zip(CHAIN, revisions):
                    if not isinstance(rev, dict) or set(rev) != {'registration_key', 'prewrite_archive', 'confirmed_archive'} or rev['registration_key'] != key:
                        add('receipt', path, 'ratings_original_revision_order:' + key)
                    else:
                        for member in ('prewrite_archive', 'confirmed_archive'):
                            check_ratings_artifact(rev.get(member), 'ratings_chain_missing_' + member + ':' + key)
            check_ratings_artifact(t.get('independent_attestation'), 'ratings_chain_independent_custody_and_predecessor_review_required')
        elif layout == 'cd-contract-original/v1':
            if path in checked_cd_contracts:
                continue
            checked_cd_contracts.add(path)
            from corporate_contract_receipt import PATH, SOURCE_IDENTITY
            if path != PATH or any(type(source.get(k)) is not type(v) or source.get(k) != v for k,v in SOURCE_IDENTITY.items()):
                add('receipt', path, 'cd_contract_layout_or_source_mismatch')
            for key in ('prewrite_archive', 'confirmed_archive', 'independent_attestation'):
                item = t.get(key)
                if not isinstance(item, dict) or not all(item.get(k) for k in ('bytes_base64', 'sha256', 'original_locator')):
                    add('receipt', path, 'cd_contract_missing_' + key)
                    continue
                try:
                    raw = base64.b64decode(item['bytes_base64'], validate=True)
                    if hashlib.sha256(raw).hexdigest() != item['sha256']:
                        add('receipt', path, 'cd_contract_artifact_pin_mismatch:' + key)
                except (ValueError, TypeError):
                    add('receipt', path, 'cd_contract_invalid_artifact_bytes:' + key)
        elif layout == 'mits-spirit-staged/v1':
            if path in checked_mits_spirits:
                continue
            checked_mits_spirits.add(path)
            from mits_spirit_staged_receipt import scope
            if not scope(source, path):
                add('receipt', path, 'spirit_staged_layout_or_source_mismatch')
            for key in ('prewrite_archive', 'confirmed_archive', 'independent_attestation'):
                item = t.get(key)
                if not isinstance(item, dict) or not all(item.get(k) for k in ('bytes_base64', 'sha256', 'original_locator')):
                    add('receipt', path, 'spirit_staged_missing_' + key)
                    continue
                try:
                    raw = base64.b64decode(item['bytes_base64'], validate=True)
                    if hashlib.sha256(raw).hexdigest() != item['sha256']:
                        add('receipt', path, 'spirit_staged_artifact_pin_mismatch:' + key)
                except (ValueError, TypeError):
                    add('receipt', path, 'spirit_staged_invalid_artifact_bytes:' + key)
        elif layout == 'mits-initiation-staged/v1':
            if path in checked_mits_initiation:
                continue
            checked_mits_initiation.add(path)
            from mits_initiation_staged_receipt import scope
            if not scope(source, path):
                add('receipt', path, 'mits_initiation_layout_or_source_mismatch')
            for key in ('prewrite_archive', 'confirmed_archive', 'independent_attestation'):
                item = t.get(key)
                if not isinstance(item, dict) or not all(item.get(k) for k in ('bytes_base64', 'sha256', 'original_locator')):
                    add('receipt', path, 'mits_initiation_missing_' + key)
                    continue
                try:
                    raw = base64.b64decode(item['bytes_base64'], validate=True)
                    if hashlib.sha256(raw).hexdigest() != item['sha256']:
                        add('receipt', path, 'mits_initiation_artifact_pin_mismatch:' + key)
                except (ValueError, TypeError):
                    add('receipt', path, 'mits_initiation_invalid_artifact_bytes:' + key)
        elif layout == 'mits-elemental-compact/v1':
            if path in checked_mits_elements:
                continue
            checked_mits_elements.add(path)
            from mits_elemental_acceptance import scope
            if not scope(source, path):
                add('receipt', path, 'mits_element_layout_or_source_mismatch')
            for key in ('prewrite_archive', 'confirmed_archive', 'independent_attestation'):
                item = t.get(key)
                if not isinstance(item, dict) or not all(item.get(k) for k in ('bytes_base64', 'sha256', 'original_locator')):
                    add('receipt', path, 'mits_element_missing_' + key)
                    continue
                try:
                    raw = base64.b64decode(item['bytes_base64'], validate=True)
                    if hashlib.sha256(raw).hexdigest() != item['sha256']:
                        add('receipt', path, 'mits_element_artifact_pin_mismatch:' + key)
                except (ValueError, TypeError):
                    add('receipt', path, 'mits_element_invalid_artifact_bytes:' + key)
        elif layout is None:
            for k in ('plan','confirm','baseline_sha256','prewrite_journal_artifact','historical_confirm_artifact','editorial_review_artifact','historical_index_receipt_artifact','historical_index_snapshot_artifact','index_commit','index_pointer'):
                if not t.get(k):
                    add('receipt', path, 'missing_historical_' + k)
            journal = t.get('prewrite_journal_artifact', {})
            for k in ('baseline','candidate','plan'):
                if not isinstance(journal, dict) or not journal.get(k):
                    add('receipt', path, 'missing_original_prewrite_' + k)
            # These observed production adapters also need the intact original
            # prewrite ZIP; separate journal members cannot replace it.
            from r3r_recent_index_receipts import MANIFEST as r3r_manifest, RECORDS, CATALOG_RECORDS, LATEST, CATALOG_AUTO
            from sota64_correction_receipts import MANIFEST as sota_manifest, SCOPES
            from sota64_communications_receipt import PATH as communications_path
            r3r_scope = (RECORDS | CATALOG_RECORDS).get(path)
            needs_zip = (source.get('manifest') == r3r_manifest and r3r_scope is not None
                         and r3r_scope[0] in (LATEST, CATALOG_AUTO)) or (
                         source.get('manifest') == sota_manifest and (path in SCOPES or path == communications_path))
            if needs_zip:
                z = t.get('historical_prewrite_zip_artifact')
                if not isinstance(z, dict) or not all(z.get(k) for k in ('bytes_base64','sha256','original_locator')):
                    add('receipt', path, 'missing_historical_prewrite_zip_artifact')
                else:
                    try:
                        raw = base64.b64decode(z['bytes_base64'], validate=True)
                        if not isinstance(z['sha256'], str) or hashlib.sha256(raw).hexdigest() != z['sha256']:
                            add('receipt', path, 'historical_prewrite_zip_artifact_pin_mismatch')
                    except (ValueError, TypeError):
                        add('receipt', path, 'historical_prewrite_zip_artifact_invalid_bytes')
        else:
            add('receipt', path, 'unsupported_historical_archive_layout')
    for path in sorted(set(transactions) - {b.get('path') for b in bindings.values() if isinstance(b, dict)}):
        add('receipt', path, 'orphan_transaction_not_bound_to_original_field')
    counts = dict(sorted(Counter(e['category'] for e in errors).items()))
    return {'protocol': 'sr3-expanded-prerequisite-triage/v1', 'status': 'TRIAGE_ONLY',
            'candidate_acceptance': False, 'formal_acceptance': False,
            'original_fields_seen': len(fields), 'paths_referenced': len({b.get('path') for b in bindings.values() if isinstance(b, dict) and b.get('path')}),
            'blocker_counts': counts, 'blockers': errors, 'next_gate': 'independent expanded_acceptance/validator.py and original editorial review'}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for n in ('review','bindings','evidence'):
        ap.add_argument('--' + n, required=True)
        ap.add_argument('--' + n + '-sha', required=True)
    args = ap.parse_args()
    try:
        result = scan(*(load_pinned(getattr(args, n),getattr(args,n+'_sha')) for n in ('review','bindings','evidence')))
        print(json.dumps(result, sort_keys=True))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(json.dumps({'status':'TRIAGE_INPUT_BLOCKED','reason':str(exc),'formal_acceptance':False},sort_keys=True))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
