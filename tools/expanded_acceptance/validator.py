#!/usr/bin/env python3
"""Read-only candidate assessment, not source or corpus certification."""
import argparse
import base64
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import yaml

from source_edition import manifest_edition_matches, record_edition_matches
from r3r_legacy_registered_edition import matches as r3r_registered_edition_matches
from binding_schema import safe_git_path, substantive_pointer, mm_registration, wastelands_registration
from tw_fresh_two_record import LAYOUT as TW_FRESH_LAYOUT, bind as bind_tw_fresh
from r3r_remote_sheet import (location as remote_sheet_location, inventory as remote_sheet_inventory,
    core_binding as remote_sheet_core_binding, monitor_binding as remote_sheet_monitor_binding,
    monitor_record as remote_sheet_monitor_record, monitor_value_matches as remote_sheet_monitor_value_matches)
from r3r_vehicle_sheet import inventory as vehicle_sheet_inventory, core_binding as vehicle_sheet_core_binding
from r3r_vehicle_threshold_receipt import record_matches as vehicle_threshold_record, binding_matches as vehicle_threshold_binding
from r3r_worksheet_literal_receipt import record_matches as worksheet_literal_record, binding_matches as worksheet_literal_binding
from corporate_duplicate_folios import applies as cd_duplicate_applies, render_pins as cd_render_pins, validate as cd_validate_duplicates
from mits_magical_power_reference import comparison_matches as mits_power_reference, record_matches as mits_power_record

PROTOCOL = 'sr3-expanded-acceptance/v1'
CLASSES = {'rule_exact', 'rule_procedure', 'equipment_stat', 'character_option', 'campaign_guidance'}


# Source-pinned exception for the genuinely unnumbered R3R vehicle sheet.
# This is only a page/edition binding, never a receipt or publication gate.
R3R_SHEET_SOURCE = {'id': 'source.fanpro-10662', 'catalog': 'FanPro10662',
                    'publisher': 'FanPro', 'edition': 'SR3', 'physical_pages': 210,
                    'manifest': 'sources/manifests/Rigger3Revised.yml',
                    'sha256': '88c3670ad4f39efebb1ee0545c222e4153bc4a5e1114e138e063e4f845a36909'}
R3R_SHEET_LABEL = 'unnumbered Vehicle Record Sheet after printed p205'
R3R_SHEET_PATH = 'rules/vehicles/r3-revised-optempo-record-sheet-conflict-pdf208.yml'
R3R_SHEET_SCOPE = ('FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG; '
                   'unnumbered original record sheet PDF208, compared with printed p75/PDF77.')


# Original PDF33 is unnumbered artwork between printed pp30 and 32. The
# surrounding record's historic range is not proof that folio 31 has rules.
R3R_SENSOR_PATH = 'rules/rigging/r3-revised-special-sensor-qualifications-p30-32.yml'
R3R_SENSOR_ID = 'rule.rigging.r3-revised-special-sensor-qualifications-p30-32'
R3R_SENSOR_SCOPE = 'FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG'


def r3r_sensor_source(source):
    return all(type(source.get(k)) is type(v) and source.get(k) == v
               for k, v in R3R_SHEET_SOURCE.items())


def r3r_sensor_folio_valid(source, page):
    if not r3r_sensor_source(source):
        return True
    physical = page.get('pdf')
    printed = page.get('printed')
    if physical == 32:
        return type(physical) is int and type(printed) is int and printed == 30
    if physical == 33:
        return (type(physical) is int and 'printed' in page and printed is None and
                page.get('disposition') == 'zero_rules' and page.get('fields') == [] and
                bool(page.get('reason')) and bool(page.get('image_review')))
    if physical == 34:
        return type(physical) is int and type(printed) is int and printed == 32
    return printed != 31


def r3r_sensor_record(source, path, record):
    if (not r3r_sensor_source(source) or path != R3R_SENSOR_PATH or
            (record.get('id'), record.get('source'), record.get('edition_scope'),
             record.get('printed_pages'), record.get('pdf_pages'), record.get('content_class')) !=
            (R3R_SENSOR_ID, source['id'], R3R_SENSOR_SCOPE, '30-32', '32-34', ['rule_exact'])):
        return False
    data = record.get('data')
    if not isinstance(data, dict):
        return False
    identity_keys = {'publication', 'provenance', 'source_sha256',
                     'source_pdf_sha256', 'original_pdf_sha256', 'original_file_sha256',
                     'sha256', 'source_id', 'catalog', 'catalog_number', 'publisher', 'edition', 'title'}
    return identity_keys.intersection(data) == {'provenance'} and data['provenance'] == {
        'publication': 'Rigger 3 Revised', 'publisher': 'FanPro',
        'catalog_number': 'FanPro10662', 'edition': 'Shadowrun Third Edition',
        'source_pdf_sha256': source['sha256'],
    }


def r3r_sheet_location(source, page):
    return (all(type(source.get(k)) is type(v) and source.get(k) == v
                for k, v in R3R_SHEET_SOURCE.items()) and
            type(page.get('pdf')) is int and page['pdf'] == 208)


def r3r_sheet_review(source, page):
    return (r3r_sheet_location(source, page) and 'printed' in page and
            page['printed'] is None and page.get('unnumbered_label') == R3R_SHEET_LABEL and
            page.get('heading') == 'Vehicle Record Sheet' and
            page.get('disposition') == 'mechanical' and bool(page.get('image_review')))


def r3r_sheet_record(source, path, record):
    if not r3r_sheet_location(source, {'pdf': 208}) or path != R3R_SHEET_PATH:
        return False
    data = record.get('data', {})
    pub, sheet = data.get('publication', {}), data.get('original_sheet', {})
    return (record.get('source') == source['id'] and
            record.get('id') == 'rule.vehicles.r3-revised-optempo-record-sheet-conflict-pdf208' and
            record.get('edition_scope') == R3R_SHEET_SCOPE and
            record.get('printed_pages') == R3R_SHEET_LABEL and record.get('pdf_pages') == '208' and
            record.get('content_class') == ['rule_exact'] and
            all(pub.get(k) == v for k, v in {'title': 'Rigger 3 Revised', 'publisher': 'FanPro',
                'catalog_number': 'FanPro10662', 'edition': 'Shadowrun Third Edition',
                'source_pdf_sha256': source['sha256']}.items()) and
            ('source_id' not in pub or pub['source_id'] == source['id']) and
            ('original_file_sha256' not in pub or pub['original_file_sha256'] == source['sha256']) and
            'printed_folio' in sheet and sheet['printed_folio'] is None and
            type(sheet.get('physical_pdf_page')) is int and sheet['physical_pdf_page'] == 208 and
            sheet.get('heading') == 'Vehicle Record Sheet')


def r3r_sheet_binding(source, page, binding, field, record):
    return (r3r_sheet_review(source, page) and binding.get('mode', 'source_local') == 'source_local' and
            field.get('class') == 'rule_exact' and
            (binding.get('pointer') == '/data/original_sheet/optempo_cost_formula/divisor' or
             field.get('lineage') == 'preserved_variant') and
            binding.get('pointer') in ('/data/original_sheet/optempo_cost_formula',
                '/data/original_sheet/optempo_cost_formula/numerator',
                '/data/original_sheet/optempo_cost_formula/divisor') and
            r3r_sheet_record(source, binding.get('path'), record))


# The existing Optempo conflict record explicitly retains the separately
# printed p75 formulation. Do not widen general record folio coverage.
R3R_OPTEMPO_PRINTED = {
    'printed_page': 75, 'physical_pdf_page': 77,
    'heading': 'Calculating Optempo Rates',
    'numerator': 'vehicle base value including all modifications, excluding Street Index',
    'divisor': 100000, 'rounding': 'nearest tenth',
    'output_unit': 'nuyen per kilometer',
}


def r3r_optempo_printed_binding(source, page, binding, field, record):
    return (r3r_sheet_record(source, binding.get('path'), record) and
            type(page.get('printed')) is int and page['printed'] == 75 and
            type(page.get('pdf')) is int and page['pdf'] == 77 and
            page.get('disposition') == 'mechanical' and bool(page.get('image_review')) and
            field.get('heading') == 'Calculating Optempo Rates' and
            field.get('class') == 'rule_exact' and field.get('kind') in ('row', 'rule') and
            field.get('lineage') == 'preserved_variant' and
            binding.get('mode', 'source_local') == 'source_local' and
            binding.get('pointer') == '/data/compared_original_rule' and
            encoded(field.get('value')) == encoded(R3R_OPTEMPO_PRINTED) and
            encoded(record.get('data', {}).get('compared_original_rule')) == encoded(R3R_OPTEMPO_PRINTED))


def r3r_optempo_variant_pair(source, fields, bindings, conflicts, fid):
    # The two exact, separately located variants must be explicitly paired;
    # a different conflict group is not evidence for this cross-page binding.
    f, p = fields[fid]
    if not all(type(source.get(k)) is type(v) and source.get(k) == v
               for k, v in R3R_SHEET_SOURCE.items()):
        return False
    for other, (of, op) in fields.items():
        ob = bindings[other]
        if (other != fid and r3r_sheet_review(source, op) and
                of.get('heading') == 'Optempo Cost' and of.get('class') == 'rule_exact' and
                of.get('kind') in ('row', 'rule') and of.get('lineage') == 'preserved_variant' and
                encoded(of.get('value')) == encoded({'numerator': 'Maintenance Cost', 'divisor': 100000}) and
                ob.get('path') == R3R_SHEET_PATH and ob.get('mode', 'source_local') == 'source_local' and
                ob.get('pointer') == '/data/original_sheet/optempo_cost_formula'):
            if any(set(c.get('fields', [])) == {fid, other} and
                   c.get('disposition') == 'preserve_distinct_variants' and c.get('reason')
                   for c in conflicts):
                return True
    return False


class Blocked(ValueError):
    pass


def need(ok, code):
    if not ok:
        raise Blocked(code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()


def pairs(items):
    out = {}
    for k, v in items:
        need(isinstance(k, str) and k not in out, 'duplicate_or_invalid_key')
        out[k] = v
    return out


class Strict(yaml.SafeLoader):
    pass


Strict.add_constructor('tag:yaml.org,2002:map', lambda loader, node: pairs(loader.construct_pairs(node)))


def parse(raw):
    return yaml.load(raw, Loader=Strict)


def pinned(path, digest):
    raw = Path(path).read_bytes()
    need(sha(raw) == digest, 'external_evidence_pin_mismatch:' + str(path))
    return json.loads(raw, object_pairs_hook=pairs)


def ptr(obj, path):
    need(isinstance(path, str) and path.startswith('/'), 'invalid_pointer')
    for p in path[1:].split('/'):
        need(not re.search(r'~(?![01])', p), 'invalid_pointer_escape')
        p = p.replace('~1', '/').replace('~0', '~')
        if isinstance(obj, list):
            need(bool(re.fullmatch(r'0|[1-9][0-9]*', p)), 'invalid_list_index')
            obj = obj[int(p)]
        else:
            obj = obj[p]
    return obj


def page_set(text):
    need(isinstance(text, str) and re.fullmatch(r'[1-9][0-9]*(?:-[1-9][0-9]*)?(?:,\s*[1-9][0-9]*(?:-[1-9][0-9]*)?)*', text), 'unsupported_page_notation')
    vals = []
    for token in text.split(','):
        a = token.strip().split('-')
        lo, hi = int(a[0]), int(a[-1])
        need(lo <= hi <= 10000, 'invalid_page_range')
        vals.extend(range(lo, hi + 1))
    need(vals == sorted(set(vals)), 'duplicate_or_unsorted_pages')
    return set(vals)


class Git:
    def __init__(self, root, head):
        self.root, self.head = Path(root), head
        self.commit(head)

    def run(self, *args):
        return subprocess.check_output(['git', '-C', str(self.root), *args], stderr=subprocess.PIPE)

    def commit(self, ref):
        need(isinstance(ref, str) and re.fullmatch(r'[0-9a-f]{40}', ref), 'full_commit_required')
        need(self.run('cat-file', '-t', ref).strip() == b'commit', 'not_commit')

    def ancestor(self, old, new):
        self.commit(old)
        self.commit(new)
        self.run('merge-base', '--is-ancestor', old, new)

    def changed(self, path, ref):
        self.commit(ref)
        parents = self.run('rev-list', '--parents', '-n', '1', ref).decode().split()
        # Inspect the complete tree delta, not a path-filtered diff. Treat a
        # rename as a deletion plus an addition; neither is a one-path write.
        need(len(parents) == 2, 'exact_path_commit_required:' + path)
        changed = self.run('diff', '--no-renames', '--name-only', '-z', parents[1], ref, '--')
        need(changed == path.encode('utf-8') + b'\0', 'exact_path_commit_required:' + path)

    def read(self, path, ref=None):
        need(safe_git_path(path), 'unsafe_path')
        return self.run('show', (ref or self.head) + ':' + path)


def artifact(a):
    raw = base64.b64decode(a['bytes_base64'], validate=True)
    need(a['original_locator'] and sha(raw) == a['sha256'], 'artifact_bytes_or_locator_mismatch')
    return raw


def assess(git, review, bindings, evidence, pdf_sha, pdf_count, duplicate_pixel_pins=None):
    s = review['source']
    need(review['protocol'] == PROTOCOL and evidence['protocol'] == PROTOCOL, 'schema_mismatch')
    need(review['reviewer'] and evidence['custodian'] and review['reviewer'] != evidence['custodian'], 'independent_review_required')
    need(s['sha256'] == pdf_sha and s['edition'] in ('SR2', 'SR3'), 'original_identity_mismatch')
    need(s['physical_pages'] == pdf_count and type(pdf_count) is int and pdf_count > 0, 'physical_page_count_mismatch')
    mp = s['manifest']
    need(mp.startswith('sources/manifests/') and mp.endswith('.yml'), 'manifest_path_required')
    mr = git.read(mp)
    manifest = parse(mr)
    for k, v in [('id', s['id']), ('source_pdf_sha256', pdf_sha), ('catalog_number', s['catalog']), ('publisher', s['publisher'])]:
        need(manifest[k] == v, 'manifest_identity_mismatch:' + k)
    need(manifest_edition_matches(s, manifest), 'manifest_identity_mismatch:edition')
    need(review['unresolved_fields'] == [], 'unresolved_original_fields')
    pages = review['pages']
    need([p['pdf'] for p in pages] == list(range(1, pdf_count + 1)), 'missing_duplicate_or_unordered_pdf_page')
    duplicate_pages = cd_validate_duplicates(s, pages, duplicate_pixel_pins)
    fields = {}
    printed = set()
    for p in pages:
        if p['pdf'] in duplicate_pages:
            continue  # exact source-bound repeat; primary obligations remain mandatory
        need(type(p['pdf']) is int and p['image_review'] and p['heading'], 'page_review_missing')
        n = p['printed']
        need(n is None or (type(n) is int and n > 0 and n not in printed), 'invalid_printed_mapping')
        if n is not None:
            printed.add(n)
        need(r3r_sensor_folio_valid(s, p), 'r3r_special_sensor_folio_mapping_mismatch')
        fs = p['fields']
        need(isinstance(fs, list), 'field_inventory_required')
        if r3r_sheet_location(s, p):
            need(r3r_sheet_review(s, p), 'r3r_sheet_exact_unnumbered_review_required')
            need(vehicle_sheet_inventory(s, p), 'r3r_vehicle_sheet_complete_inventory_required')
        if remote_sheet_location(s, p):
            need(remote_sheet_inventory(s, p), 'r3r_remote_sheet_complete_inventory_required')
        if p['disposition'] == 'mechanical':
            need(fs and (n is not None or r3r_sheet_review(s, p) or remote_sheet_inventory(s, p)), 'missing_page_mechanics_or_unsupported_unnumbered_mechanics')
        else:
            need(not fs and p['disposition'] in ('zero_rules', 'owner_omission') and p['reason'], 'explicit_zero_rule_disposition_required')
            if p['disposition'] == 'owner_omission':
                need(p['owner_authority'] and p['no_page_credit'] is True, 'omission_authority_required')
        for f in fs:
            fid = f['id']
            need(fid and fid not in fields and f['heading'] and f['class'] in CLASSES and f['kind'] in ('rule', 'row', 'condition', 'exception', 'example', 'procedure'), 'invalid_obligation')
            need(f['lineage'] in ('sr3_effective', 'sr3_optional', 'sr2_unsuperseded', 'sr2_superseded', 'preserved_variant'), 'lineage_required')
            need(not (s['edition'] == 'SR2' and f['lineage'].startswith('sr3')) and not (s['edition'] == 'SR3' and f['lineage'].startswith('sr2')), 'wrong_lineage_edition')
            if f['lineage'].startswith('sr2'):
                need(f['precedence_review'] and (f['lineage'] != 'sr2_superseded' or f['named_successor']), 'legacy_precedence_missing')
            need(f['value'] is not None and f['value'] != '' and f['value'] != [] and f['value'] != {}, 'empty_mechanical_value')
            fields[fid] = (f, p)
    for item in review['unrepresented_printed']:
        n = item['printed']
        need(type(n) is int and n > 0 and n not in printed and item['reason'] and item['authority'] and item['no_page_credit'] is True and item['disposition'] in ('accepted_scan_omission', 'original_folio_not_present'), 'unrepresented_printed_unresolved')
        printed.add(n)
    need(sorted(printed) == review['expected_printed_folios'], 'printed_folio_inventory_gap')
    need(fields and set(bindings) == set(fields), 'missing_or_extra_obligation_binding')
    conflicts = review['contradictions']
    seen = set()
    for c in conflicts:
        ids = c['fields']
        need(len(set(ids)) >= 2 and set(ids) <= set(fields) and c['disposition'] == 'preserve_distinct_variants' and c['reason'], 'unresolved_or_collapsed_contradiction')
        need(len({encoded(fields[i][0]['value']) for i in ids}) >= 2, 'contradiction_values_collapsed')
        need(all(fields[i][0]['lineage'] == 'preserved_variant' for i in ids), 'contradiction_lineage_missing')
        seen.update(ids)
    need(seen == {i for i, (f, _) in fields.items() if f['lineage'] == 'preserved_variant'}, 'unmapped_variant')
    cache = {}
    archive_diagnostics = {}
    for fid, (f, p) in fields.items():
        b = bindings[fid]
        if b.get('mode') == 'sr3-accepted-core-equivalence/v1':
            need(p['printed'] is not None or remote_sheet_core_binding(s, p, f, b) or vehicle_sheet_core_binding(s, p, f, b), 'unnumbered_cross_source_equivalence_unsupported')
            from core_equivalence import verify as verify_accepted_core_equivalence
            archive_diagnostics['core_equivalence:' + fid] = verify_accepted_core_equivalence(
                git, s, f, p, b, evidence.get('accepted_core_equivalence'),
                review['reviewer'], evidence['custodian'])
            continue
        need(b.get('mode', 'source_local') == 'source_local', 'unsupported_binding_mode:' + fid)
        path = b['path']
        need(substantive_pointer(b, f, s, p), 'cosmetic_binding:' + fid)
        if path not in cache:
            e = evidence['transactions'][path]
            from r3r_chassis_chain import scope as chassis_chain_scope
            if chassis_chain_scope(s, path):
                need(e.get('layout') == 'r3r-chassis-chain/v1', 'chassis_two_original_revisions_required')
            if e.get('layout') == 'split_archive/v1':
                from receipt_binding import bind_archive
                r, archive_diagnostics[path] = bind_archive(git, s, path, e, review['reviewer'], evidence['custodian'])
            elif e.get('layout') == 'cd-framework-chain/v1':
                from corporate_download_successor import bind_chain
                r, archive_diagnostics[path] = bind_chain(git, s, path, e, review['reviewer'], evidence['custodian'], parse, artifact)
            elif e.get('layout') == 'cd-equipment-chain/v1':
                from corporate_equipment_chain import bind_chain
                r, archive_diagnostics[path] = bind_chain(git, s, path, e, review['reviewer'], evidence['custodian'], parse, artifact)
            elif e.get('layout') == 'r3r-chassis-chain/v1':
                from r3r_chassis_chain import bind_chain
                r, archive_diagnostics[path] = bind_chain(git, s, path, e, review['reviewer'], evidence['custodian'], artifact)
            elif e.get('layout') == 'cd-ratings-chain/v1':
                from corporate_ratings_chain import bind_chain
                r, archive_diagnostics[path] = bind_chain(git, s, path, e, review['reviewer'], evidence['custodian'], parse, artifact)
            elif e.get('layout') == 'cd-contract-original/v1':
                from corporate_contract_receipt import bind
                r, archive_diagnostics[path] = bind(git, s, path, e, review['reviewer'], evidence['custodian'], parse, artifact)
            elif e.get('layout') == 'mits-spirit-staged/v1':
                from mits_spirit_staged_receipt import bind
                r, archive_diagnostics[path] = bind(git, s, path, e, review['reviewer'], evidence['custodian'], artifact)
            elif e.get('layout') == 'mits-initiation-staged/v1':
                from mits_initiation_staged_receipt import bind
                r, archive_diagnostics[path] = bind(git, s, path, e, review['reviewer'], evidence['custodian'], artifact)
            elif e.get('layout') == 'mits-elemental-compact/v1':
                from mits_elemental_acceptance import bind
                r, archive_diagnostics[path] = bind(git, s, path, e, review['reviewer'], evidence['custodian'], artifact)
            elif e.get('layout') == TW_FRESH_LAYOUT:
                r, archive_diagnostics[path] = bind_tw_fresh(
                    git, s, path, e, review['reviewer'], evidence['custodian'],
                    parse, ptr, blob, sha, encoded, artifact)
            else:
                need('layout' not in e, 'unsupported_transaction_layout')
                rraw = git.read(path)
                r = parse(rraw)
                plan, receipt = e['plan'], e['confirm']
                need(e['historical_confirm_artifact'] and e['prewrite_journal_artifact'] and e['editorial_review_artifact'], 'historical_evidence_missing:' + path)
                journal = e['prewrite_journal_artifact']
                baseline_raw = artifact(journal['baseline'])
                need(artifact(journal['candidate']) == rraw and sha(baseline_raw) == e['baseline_sha256'] and json.loads(artifact(journal['plan']), object_pairs_hook=pairs) == plan, 'historical_journal_bytes_mismatch')
                frozen = lambda rec: {k: v for k, v in rec.items() if k not in {'headline', 'summary', 'framing'}}
                need(encoded(frozen(parse(baseline_raw))) == encoded(frozen(r)) and sha(encoded(frozen(r))) == plan['immutable_sha256'], 'historical_immutable_mismatch')
                need(json.loads(artifact(e['historical_confirm_artifact']), object_pairs_hook=pairs) == receipt, 'historical_confirm_artifact_mismatch')
                editorial = json.loads(artifact(e['editorial_review_artifact']), object_pairs_hook=pairs)
                need(editorial['source'] == s['id'] and editorial['source_sha256'] == pdf_sha and editorial['edition'] == s['edition'] and editorial['publisher'] == s['publisher'] and editorial['catalog'] == s['catalog'] and editorial['path'] == path and editorial['candidate_sha256'] == sha(rraw) and editorial['baseline_sha256'] == e['baseline_sha256'] and editorial['baseline_reviewed_independently'] is True and editorial['candidate_reviewed_independently'] is True and editorial['nested_text_reviewed'] is True and editorial['printed_pages'] == r['printed_pages'] and editorial['pdf_pages'] == r['pdf_pages'] and editorial['reviewed_edition_scope'] == r['edition_scope'], 'editorial_evidence_mismatch')
                need(re.fullmatch(r'[0-9a-f]{64}', e['baseline_sha256']) and re.fullmatch(r'[0-9a-f]{64}', plan['immutable_sha256']), 'journal_digest_missing')
                need(plan['protocol'] == 'sr3-gate/v1' and plan['status'] == 'preflighted', 'historical_prepare_missing')
                commit, index_commit = receipt['commit_sha'], e['index_commit']
                need(receipt == {**plan, 'status': 'verified', 'commit_sha': commit, 'readback_blob_sha': blob(rraw)}, 'historical_confirm_mismatch')
                for k, v in [('path', path), ('source', s['id']), ('pdf_sha256', pdf_sha), ('record_id', r['id']), ('printed_pages', r['printed_pages']), ('pdf_pages', r['pdf_pages']), ('candidate_sha256', sha(rraw)), ('expected_blob_sha', blob(rraw))]:
                    need(plan[k] == v, 'historical_plan_mismatch:' + k)
                need(r['source'] == s['id'] and r['edition_scope'] == editorial['reviewed_edition_scope'], 'record_source_or_edition_mismatch')
                git.changed(path, commit)
                git.changed(mp, index_commit)
                git.ancestor(commit, index_commit)
                git.ancestor(index_commit, git.head)
                need(git.read(path, commit) == rraw, 'semantic_commit_bytes_mismatch')
                ip = e['index_pointer']
                historical_ip = e.get('historical_index_pointer', ip)
                entry = ptr(manifest, ip)
                historical_manifest = parse(git.read(mp, index_commit))
                for k in ('id', 'source_pdf_sha256', 'catalog_number', 'publisher'):
                    need(historical_manifest[k] == manifest[k], 'index_source_identity_mismatch:' + k)
                need(manifest_edition_matches(s, historical_manifest), 'index_source_identity_mismatch:edition')
                need(encoded(entry) == encoded(ptr(historical_manifest, historical_ip)), 'index_history_mismatch')
                if mp == 'sources/manifests/TargetWastelands.yml':
                    wastelands_registration(s, r, plan, receipt, entry, ip)
                    if historical_ip != ip:
                        wastelands_registration(s, r, plan, receipt, entry, historical_ip)
                else:
                    for k, v in [('id', r['id']), ('path', path), ('commit', commit), ('blob', blob(rraw)), ('gate', 'verified')]:
                        need(entry[k] == v, 'unindexed_or_changed_record:' + k)
                    if 'content_class' in entry:
                        need(r['content_class'] == [entry['content_class']], 'index_class_mismatch')
                    else:
                        mm_registration(s, r, plan, receipt, e['baseline_sha256'], entry, ip)
                        if historical_ip != ip:
                            mm_registration(s, r, plan, receipt, e['baseline_sha256'], entry, historical_ip)
            need(record_edition_matches(s, r) or r3r_registered_edition_matches(git, s, path, r, parse, ptr, blob, encoded) or r3r_sensor_record(s, path, r) or r3r_sheet_record(s, path, r) or remote_sheet_monitor_record(s, path, r) or vehicle_threshold_record(s, path, r) or worksheet_literal_record(s, path, r), 'record_source_or_edition_mismatch:' + path)
            cache[path] = r
        r = cache[path]
        need(r['content_class'] == [f['class']], 'bound_class_mismatch:' + fid)
        if p['printed'] is None and remote_sheet_monitor_binding(s, p, f, b):
            # All source-local archival/registration and class checks above
            # remain mandatory; this exception only resolves page/value binding.
            comparisons = evidence.get('worksheet_cross_page_comparisons', {})
            need(isinstance(comparisons, dict), 'r3r_remote_sheet_monitor_comparison_inventory_required')
            need(remote_sheet_monitor_value_matches(git, s, p, f, b, r,
                 comparisons.get(fid),
                 review['reviewer'], evidence['custodian']),
                 'r3r_remote_sheet_monitor_cross_page_evidence_required:' + fid)
            continue
        if p['printed'] is None:
            need(r3r_sheet_binding(s, p, b, f, r) or (vehicle_threshold_binding(s, p, f, b) and vehicle_threshold_record(s, b['path'], r)) or (worksheet_literal_binding(s, p, f, b) and worksheet_literal_record(s, b['path'], r)), 'bound_unnumbered_page_mismatch:' + fid)
        elif 'same_source_reference' in b:
            comparisons = evidence.get('same_source_reference_comparisons', {})
            need(isinstance(comparisons, dict) and mits_power_reference(s, fid, fields, bindings, comparisons.get(fid), review['reviewer'], evidence['custodian']) and mits_power_record(r, blob(git.read(path))), 'same_source_reference_proof_required:' + fid)
        elif r3r_optempo_printed_binding(s, p, b, f, r):
            need(r3r_optempo_variant_pair(s, fields, bindings, conflicts, fid),
                 'r3r_optempo_exact_variant_pair_required:' + fid)
        else:
            need(p['printed'] in page_set(r['printed_pages']) and p['pdf'] in page_set(r['pdf_pages']), 'bound_page_mismatch:' + fid)
        need(encoded(ptr(r, b['pointer'])) == encoded(f['value']), 'typed_field_mismatch:' + fid)
    return {'protocol': PROTOCOL, 'status': 'PASS', 'source': s['id'], 'manifest_blob': blob(mr), 'head': git.head, 'source_sha256': pdf_sha, 'fields': len(fields), 'physical_pages_checked': pdf_count, 'records_checked': len(cache), 'accepted_core_match_candidates': sum(k.startswith('core_equivalence:') for k in archive_diagnostics), 'archive_diagnostics': archive_diagnostics, 'formal_acceptance': False, 'engine_certified': False, 'global_pages_advanced': 0}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('repo', 'head', 'pdf', 'review', 'review-sha', 'bindings', 'bindings-sha', 'evidence', 'evidence-sha'):
        ap.add_argument('--' + name, required=True)
    a = ap.parse_args()
    try:
        git = Git(a.repo, a.head)
        review = pinned(a.review, a.review_sha)
        bindings = pinned(a.bindings, a.bindings_sha)
        evidence = pinned(a.evidence, a.evidence_sha)
        import fitz
        with fitz.open(a.pdf) as doc:
            need(doc.is_pdf, 'original_pdf_required')
            count = len(doc)
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            for name in ('preservation_method.py', 'connector_preflight.py'):
                (t / name).write_bytes(git.read('tools/ingestion/' + name))
            (t / 'manifest.yml').write_bytes(git.read(review['source']['manifest']))
            out = subprocess.check_output([sys.executable, str(t / 'preservation_method.py'), 'verify-source', str(Path(a.pdf).resolve()), str(t / 'manifest.yml')])
            verification = json.loads(out)
        pdf_sha = sha(Path(a.pdf).read_bytes())
        need(verification['status'] == 'source_pdf_hash_verified' and verification['source'] == review['source']['id'] and verification['sha256'] == pdf_sha, 'actual_source_verification_required')
        duplicate_pixel_pins = None
        if cd_duplicate_applies(review['source']):
            with fitz.open(a.pdf) as doc:
                duplicate_pixel_pins = cd_render_pins(doc)
        result = assess(git, review, bindings, evidence, pdf_sha, count, duplicate_pixel_pins)
        # assess() is the structural comparison; the CLI additionally proves
        # each actual historical registration transition, for both layouts.
        from index_transition import verify as verify_index_transition
        transitions = {}
        for path in sorted({b['path'] for b in bindings.values() if b.get('mode', 'source_local') == 'source_local'}):
            e = evidence['transactions'][path]
            record = parse(git.read(path))
            if e.get('layout') == 'cd-framework-chain/v1':
                # The source-pinned backend has verified every original exact-path
                # semantic/index commit and historical append-only transition.
                d = result['archive_diagnostics'][path]
                need(d['status'] == 'consistent_independently_bound_chain', 'cd_chain_independent_binding_required')
                transitions[path] = {'status': 'new_or_changed_verified_registration',
                                     'layout': d['layout'], 'revisions': d['revisions'], 'formal_acceptance': False}
                continue
            if e.get('layout') == 'cd-equipment-chain/v1':
                d = result['archive_diagnostics'][path]
                need(d['status'] == 'consistent_independently_bound_equipment_chain', 'cd_equipment_independent_binding_required')
                transitions[path] = {'status': 'new_or_changed_verified_registration', 'layout': d['layout'],
                                     'revisions': d['revisions'], 'formal_acceptance': False}
                continue
            if e.get('layout') == 'r3r-chassis-chain/v1':
                d = result['archive_diagnostics'][path]
                need(d['status'] == 'consistent_independently_bound_chassis_chain', 'chassis_chain_independent_binding_required')
                transitions[path] = {'status': 'new_or_changed_verified_registration', 'layout': d['layout'],
                                     'revisions': d['revisions'], 'formal_acceptance': False}
                continue
            if e.get('layout') == 'cd-ratings-chain/v1':
                d = result['archive_diagnostics'][path]
                need(d['status'] == 'consistent_independently_bound_ratings_chain', 'ratings_chain_independent_binding_required')
                transitions[path] = {'status': 'new_or_changed_verified_registration', 'layout': d['layout'],
                                     'revisions': d['revisions'], 'formal_acceptance': False}
                continue
            if e.get('layout') == 'cd-contract-original/v1':
                d = result['archive_diagnostics'][path]
                need(d['status'] == 'consistent_independently_bound_contract', 'cd_contract_independent_binding_required')
                transitions[path] = {'status': 'new_or_changed_verified_registration', 'layout': d['layout'],
                                     'index_commit': d['index_commit'], 'index_parent': d['index_parent'],
                                     'index_pointer': d['index_pointer'], 'formal_acceptance': False}
                continue
            if e.get('layout') == 'mits-spirit-staged/v1':
                d = result['archive_diagnostics'][path]
                need(d['status'] == 'consistent_independently_bound_spirit_history', 'spirit_staged_independent_binding_required')
                transitions[path] = d['transition']
                continue
            if e.get('layout') == 'mits-initiation-staged/v1':
                d = result['archive_diagnostics'][path]
                need(d['status'] == 'consistent_independently_bound_initiation_history', 'mits_initiation_independent_binding_required')
                transitions[path] = d['transition']
                continue
            if e.get('layout') == 'mits-elemental-compact/v1':
                d = result['archive_diagnostics'][path]
                need(d['status'] == 'consistent_independently_bound_elemental_history', 'mits_element_independent_binding_required')
                transitions[path] = d['transition']
                continue
            if e.get('layout') == TW_FRESH_LAYOUT:
                d = result['archive_diagnostics'][path]
                need(d['status'] == 'consistent_owner_approved_fresh_evidence', 'tw_fresh_binding_required')
                transitions[path] = d['transition']
                continue
            if e.get('layout') == 'split_archive/v1':
                d = result['archive_diagnostics'][path]
                pointer = '/' + d['registration_key'].replace('~', '~0').replace('/', '~1')
                index_commit, semantic_commit = d['index_commit'], d['semantic_commit']
            else:
                pointer = e.get('historical_index_pointer', e['index_pointer'])
                index_commit, semantic_commit = e['index_commit'], e['confirm']['commit_sha']
            transitions[path] = verify_index_transition(
                git, review['source']['manifest'], index_commit, pointer,
                (record['id'], path, semantic_commit, blob(git.read(path))), parse, ptr, blob)
        result['index_registration_transitions'] = transitions
        # Original local index artifacts are distinct from present-day Git
        # history. Inline evidence must retain both; split archives already
        # bind their original receipt and snapshot in bind_archive().
        from inline_index_receipt import verify as verify_inline_index_receipt
        original_index_artifacts = {}
        for path, transition in transitions.items():
            e = evidence['transactions'][path]
            if e.get('layout') not in (TW_FRESH_LAYOUT, 'split_archive/v1', 'cd-framework-chain/v1', 'mits-elemental-compact/v1', 'mits-spirit-staged/v1', 'mits-initiation-staged/v1', 'cd-contract-original/v1', 'cd-equipment-chain/v1', 'cd-ratings-chain/v1', 'r3r-chassis-chain/v1'):
                original_index_artifacts[path] = verify_inline_index_receipt(
                    git, review['source']['manifest'], e, transition)
        result['original_inline_index_artifacts'] = original_index_artifacts
        result['owner_approved_fresh_records'] = {p: result['archive_diagnostics'][p]
            for p in transitions if evidence['transactions'][p].get('layout') == TW_FRESH_LAYOUT}
        # A corrected same-ID M&M record retains both original registrations.
        # Never pass the newest receipt alone when the predecessor is present.
        from mm_successor import PATH as mm_successor_path, verify as verify_mm_successor
        successor_chains = {path: result['archive_diagnostics'][path] for path in transitions
                            if evidence['transactions'][path].get('layout') in ('cd-framework-chain/v1', 'cd-equipment-chain/v1', 'cd-ratings-chain/v1', 'r3r-chassis-chain/v1')}
        if mm_successor_path in transitions:
            e = evidence['transactions'][mm_successor_path]
            successor_chains[mm_successor_path] = verify_mm_successor(
                git, review['source'], e, review['reviewer'], evidence['custodian'],
                parse, ptr, blob, sha, encoded, artifact, pairs)
        result['successor_chains'] = successor_chains
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            for name in ('ingestion_gate.py', 'connector_preflight.py'):
                (t / name).write_bytes(git.read('tools/ingestion/' + name))
            for path in sorted({b['path'] for b in bindings.values() if b.get('mode', 'source_local') == 'source_local'}):
                e = evidence['transactions'][path]
                if e.get('layout') in (TW_FRESH_LAYOUT, 'split_archive/v1', 'cd-framework-chain/v1', 'mits-elemental-compact/v1', 'mits-spirit-staged/v1', 'mits-initiation-staged/v1', 'cd-contract-original/v1', 'cd-equipment-chain/v1', 'cd-ratings-chain/v1', 'r3r-chassis-chain/v1'):
                    continue  # A bound archive rechecks its originals; fresh evidence asserts no historical replay.
                j = e['prewrite_journal_artifact']
                (t / 'baseline.yml').write_bytes(artifact(j['baseline']))
                (t / 'candidate.yml').write_bytes(artifact(j['candidate']))
                actual = subprocess.check_output([sys.executable, str(t / 'ingestion_gate.py'), 'prepare', str(t / 'baseline.yml'), str(t / 'candidate.yml'), path, review['source']['id'], pdf_sha])
                need(json.loads(actual) == e['plan'], 'present_day_prepare_recheck_mismatch:' + path)
        result['present_day_prepare_rechecked'] = result['records_checked'] - len(result['owner_approved_fresh_records'])
        result.update(source_verification=verification, review_sha256=a.review_sha, bindings_sha256=a.bindings_sha, evidence_sha256=a.evidence_sha, validator_blob=blob(Path(__file__).read_bytes()))
        print(json.dumps(result, sort_keys=True))
        return 0
    except (ValueError, TypeError, KeyError, IndexError, OSError, subprocess.SubprocessError, yaml.YAMLError, ImportError, zipfile.BadZipFile, AttributeError) as exc:
        print(json.dumps({'protocol': PROTOCOL, 'status': 'BLOCKED', 'reason': str(exc), 'formal_acceptance': False, 'global_pages_advanced': 0}))
        return 1


if __name__ == '__main__':
    sys.exit(main())
