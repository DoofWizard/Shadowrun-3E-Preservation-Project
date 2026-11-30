"""Read-only diagnostic for the observed MitS compact split journal format.

The supplied Git pins must come from independent authenticated observations.
This does not prove custody, chronology, original field coverage or acceptance.
"""
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

import yaml

SOURCE = 'source.mits'
SOURCE_SHA = 'd96829f0393ed61052d7d7b8ab9e355c37156788dd5594ff4bd1e30df6eed427'
MANIFEST = 'sources/manifests/MitS.yml'
PRE = {'baseline.yml', 'candidate.yml', 'plan.json', 'review.json'}
POST = PRE | {'readback.yml', 'confirm.json', 'index-receipt.json', 'manifest-proposal.yml'}
RECEIPT = {'index_commit', 'manifest_blob', 'prior_manifest_blob', 'exact_readback', 'registration_present', 'global_page_credit'}


def need(ok, code):
    if not ok:
        raise ValueError(code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()


def pairs(items):
    out = {}
    for k, v in items:
        need(isinstance(k, str) and k not in out, 'mits_duplicate_or_invalid_key')
        out[k] = v
    return out


class Strict(yaml.SafeLoader):
    pass


Strict.add_constructor('tag:yaml.org,2002:map', lambda loader, node: pairs(loader.construct_pairs(node)))


def parse(raw):
    return yaml.load(raw, Loader=Strict)


def load(raw):
    return json.loads(raw, object_pairs_hook=pairs)


def exact(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def pin(v):
    return isinstance(v, str) and re.fullmatch('[0-9a-f]{40}', v) is not None


def archive(raw, expected_sha, names):
    need(sha(raw) == expected_sha, 'mits_archive_pin_mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos = z.infolist()
        ns = [x.filename for x in infos]
        need(len(ns) == len(set(ns)), 'mits_duplicate_member')
        prefix = 'journal/' if 'journal/' in ns else ''
        need(set(ns) == {prefix + n for n in names} | ({'journal/'} if prefix else set()), 'mits_archive_member_schema')
        need(sum(x.file_size for x in infos) <= 32 * 1024 * 1024, 'mits_archive_size')
        need(all(stat.S_IFMT(x.external_attr >> 16) in (0, stat.S_IFDIR if x.is_dir() else stat.S_IFREG) for x in infos), 'mits_archive_member_type')
        return {n: z.read(prefix + n) for n in names}


def page_range(text):
    need(isinstance(text, str) and re.fullmatch('[1-9][0-9]*(?:-[1-9][0-9]*)?', text), 'mits_unsupported_page_range')
    parts = list(map(int, text.split('-')))
    need(parts[0] <= parts[-1], 'mits_invalid_page_range')
    return [parts[0], parts[-1]]


def registration(manifest, expected):
    need(manifest['id'] == SOURCE and manifest['source_pdf_sha256'] == SOURCE_SHA and manifest['catalog_number'] == 'FASA7907' and manifest['edition'] == 'SR3' and manifest['publisher'] == 'FASA Corporation', 'mits_manifest_identity')
    rows = manifest['verified_source_specific_rule_sections']
    hits = [(i, row) for i, row in enumerate(rows) if row.get('record_id') == expected['record_id'] and row.get('path') == expected['path'] and row.get('commit') == expected['commit'] and row.get('blob') == expected['blob']]
    need(len(hits) == 1, 'mits_missing_or_duplicate_registration')
    i, row = hits[0]
    need(all(k in row and exact(row[k], v) for k, v in expected.items()), 'mits_registration_exact_fields')
    need(isinstance(row.get('section'), str) and bool(row['section'].strip()), 'mits_registration_section_missing')
    return i, row


def inspect(pre, post, pre_sha, post_sha, gate, pins, live_manifest):
    a, b = archive(pre, pre_sha, PRE), archive(post, post_sha, POST)
    need(all(a[n] == b[n] for n in PRE), 'mits_prewrite_changed')
    p, c, idx, rev = (load(b[n]) for n in ('plan.json', 'confirm.json', 'index-receipt.json', 'review.json'))
    raw, mr = b['candidate.yml'], b['manifest-proposal.yml']
    r = parse(raw)
    need(p['protocol'] == 'sr3-gate/v1' and p['status'] == 'preflighted' and p['source'] == r['source'] == rev['source'] == SOURCE and p['pdf_sha256'] == rev['source_sha256'] == SOURCE_SHA and r['edition_scope'] == 'SR3' and r['content_class'] in (['rule_exact'], ['character_option']), 'mits_original_identity')
    need(p['record_id'] == r['id'] and p['printed_pages'] == r['printed_pages'] and p['pdf_pages'] == r['pdf_pages'] and rev['printed_pages'] == page_range(r['printed_pages']) and rev['pdf_pages'] == page_range(r['pdf_pages']), 'mits_page_identity')
    need(isinstance(rev['source_review'], str) and rev['source_review'].strip() and pin(rev['prior_blob']), 'mits_original_review_missing')
    need(set(idx) == RECEIPT and idx['exact_readback'] is True and idx['registration_present'] is True and type(idx['global_page_credit']) is int and idx['global_page_credit'] == 0, 'mits_compact_receipt_schema')
    need(all(pin(pins[k]) for k in ('semantic_commit', 'semantic_blob', 'live_blob', 'index_commit', 'index_blob', 'parent_manifest_blob', 'prior_record_blob')), 'mits_independent_git_pins_required')
    need(pins['semantic_commit'] == c['commit_sha'] and blob(raw) == p['expected_blob_sha'] == c['readback_blob_sha'] == pins['semantic_blob'] == pins['live_blob'] and sha(raw) == p['candidate_sha256'] and b['readback.yml'] == raw, 'mits_exact_record_readback')
    need(pins['index_commit'] == idx['index_commit'] and blob(mr) == idx['manifest_blob'] == pins['index_blob'] and idx['prior_manifest_blob'] == pins['parent_manifest_blob'] and rev['prior_blob'] == pins['prior_record_blob'], 'mits_exact_index_or_predecessor_pin')
    need(exact(c, dict(p, status='verified', commit_sha=pins['semantic_commit'], readback_blob_sha=pins['semantic_blob'])), 'mits_original_confirm_mismatch')
    expected = {'record_id': p['record_id'], 'path': p['path'], 'range_printed': rev['printed_pages'], 'range_pdf': rev['pdf_pages'], 'gate': 'verified', 'commit': pins['semantic_commit'], 'blob': pins['semantic_blob'], 'candidate_sha256': p['candidate_sha256'], 'immutable_sha256': p['immutable_sha256'], 'source_sha256': SOURCE_SHA, 'original_image_review': 'complete_for_record', 'prior_blob': pins['prior_record_blob'], 'global_page_credit': 0}
    i, historic = registration(parse(mr), expected)
    j, current = registration(parse(live_manifest), expected)
    need(exact(historic, current), 'mits_current_registration_changed')
    with tempfile.TemporaryDirectory() as d:
        t = Path(d)
        for n in ('baseline.yml', 'candidate.yml', 'plan.json'):
            (t/n).write_bytes(a[n])
        def run(*args):
            return load(subprocess.check_output([sys.executable, str(Path(gate).resolve()), *map(str, args)]))
        need(exact(run('prepare', t/'baseline.yml', t/'candidate.yml', p['path'], SOURCE, SOURCE_SHA), p), 'mits_prepare_recheck')
        need(exact(run('confirm', t/'plan.json', t/'candidate.yml', c['commit_sha'], c['readback_blob_sha']), c), 'mits_confirm_recheck')
    return {'status': 'BLOCKED', 'journal_consistency': 'consistent_compact_stored_evidence', 'reason': 'independent_custody_complete_original_inventory_and_full_git_transition_required', 'path': p['path'], 'semantic_commit': c['commit_sha'], 'semantic_blob': c['readback_blob_sha'], 'index_commit': idx['index_commit'], 'index_blob': idx['manifest_blob'], 'historical_pointer': '/verified_source_specific_rule_sections/' + str(i), 'current_pointer': '/verified_source_specific_rule_sections/' + str(j), 'pre_sha256': pre_sha, 'post_sha256': post_sha, 'review_sha256': sha(b['review.json']), 'present_day_prepare_rechecked': True, 'present_day_confirm_rechecked': True, 'formal_acceptance': False, 'global_pages_advanced': 0}
