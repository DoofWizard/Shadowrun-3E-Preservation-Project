"""Read-only FASA7125 single original contract transaction binding."""
import subprocess
import sys
import tempfile
from pathlib import Path

from archive_adapter import blob, sha, load_json, require
from corporate_download_binding import SOURCE as SOURCE_IDENTITY
from corporate_download_successor import root_archive, exact, parent, PRE, POST

LAYOUT = 'cd-contract-original/v1'
PATH = 'rules/campaign/corporate-download-cross-contract-conditions-p57.yml'
RECORD = 'rule.campaign.corporate-download-cross-contract-conditions-p57'
KEY = 'cross_embedded_contract_conditions_2026_11_29'
MP = SOURCE_IDENTITY['manifest']
SID = SOURCE_IDENTITY['id']
SHA = SOURCE_IDENTITY['sha256']


def matching_registrations(doc):
    found = []
    def walk(node, ancestors):
        if not isinstance(node, (dict, list)):
            return
        require(id(node) not in ancestors, 'cd_contract_cyclic_manifest')
        ancestors = ancestors | {id(node)}
        if isinstance(node, dict):
            if any(node.get(k) == RECORD for k in ('record', 'id', 'record_id')) or any(node.get(k) == PATH for k in ('path', 'record_path')):
                found.append(node)
            children = node.values()
        else:
            children = node
        for child in children:
            walk(child, ancestors)
    walk(doc, frozenset())
    return found


def transition(before, after, live):
    require(KEY not in before and KEY in after and KEY in live and
            exact(before, {k: v for k, v in after.items() if k != KEY}),
            'cd_contract_not_append_only')
    require(exact(after[KEY], live[KEY]) and not matching_registrations(before) and
            exact(matching_registrations(after), [after[KEY]]) and
            exact(matching_registrations(live), [live[KEY]]), 'cd_contract_registration_changed_or_duplicate')


def registration(entry, expected):
    groups = ['duration', 'readiness', 'outside_work_and_priority', 'cancellation_and_pay_recovery',
              'product_payment', 'experimental_equipment_option']
    require(isinstance(entry, dict) and set(entry) == set(expected) | {'newly_confirmed_contract_field_groups', 'disposition'} and
            all(exact(entry[k],v) for k,v in expected.items()) and exact(entry['newly_confirmed_contract_field_groups'], groups) and
            isinstance(entry['disposition'], str) and entry['disposition'].strip(), 'cd_contract_index_binding_mismatch')


def verify(git, source, transaction, parse, artifact):
    require(all(type(source.get(k)) is type(v) and source.get(k) == v for k,v in SOURCE_IDENTITY.items()), 'cd_contract_source_identity')
    require(transaction.get('layout') == LAYOUT, 'cd_contract_layout')
    require(git.run('rev-parse', '--is-shallow-repository').strip() == b'false', 'cd_contract_full_history_required')
    pre, post = artifact(transaction['prewrite_archive']), artifact(transaction['confirmed_archive'])
    a, b = root_archive(pre, PRE), root_archive(post, POST)
    require(all(a[n] == b[n] for n in PRE), 'cd_contract_prewrite_changed')
    raw, baseline, snapshot = a['candidate.yml'], a['baseline.yml'], b['indexed-manifest.yml']
    record, review = parse(raw), load_json(a['source-review.json'])
    plan, confirm, receipt = (load_json(b[n]) for n in ('plan.json','confirmation.json','index-readback.json'))
    sem, idx = confirm['commit_sha'], receipt['index_commit']
    expected = {'id': RECORD, 'source': SID, 'edition_scope': 'SR3', 'content_class': ['rule_procedure'], 'printed_pages': '56-57', 'pdf_pages': '62-63'}
    require(all(exact(record.get(k), v) for k,v in expected.items()), 'cd_contract_record_identity')
    pins = {'protocol': 'sr3-gate/v1', 'status': 'preflighted', 'record_id': RECORD, 'path': PATH, 'source': SID, 'pdf_sha256': SHA,
            'printed_pages': '56-57', 'pdf_pages': '62-63', 'candidate_sha256': sha(raw), 'expected_blob_sha': blob(raw)}
    require(all(exact(plan.get(k), v) for k,v in pins.items()) and exact(confirm, {**plan,'status':'verified','commit_sha':sem,'readback_blob_sha':blob(raw)}), 'cd_contract_original_gate_mismatch')
    expect_receipt = {'semantic_commit':sem,'semantic_blob':blob(raw),'semantic_readback_bytes':len(raw),'index_commit':idx,
                      'index_blob':blob(snapshot),'index_readback_bytes':len(snapshot),'actual_readback_exact':True,'index_sha256':sha(snapshot)}
    require(exact(receipt, expect_receipt), 'cd_contract_index_receipt_mismatch')
    git.changed(PATH, sem); git.changed(MP, idx)
    sp, ip = parent(git, sem), parent(git, idx)
    require(ip == sem and not git.run('ls-tree','-z',sp,'--',PATH), 'cd_contract_new_record_transition_required')
    git.ancestor(idx, git.head)
    require(git.read(PATH,sem) == git.read(PATH,idx) == git.read(PATH) == raw and git.read(MP,idx) == snapshot and
            git.run('rev-list','--full-history',f'{sem}..{git.head}','--',PATH).strip() == b'', 'cd_contract_exact_git_bytes_required')
    before, after, live = parse(git.read(MP,ip)), parse(snapshot), parse(git.read(MP))
    for doc in (before,after,live):
        require(all(exact(doc.get(k),v) for k,v in {'id':SID,'catalog_number':'FASA7125','publisher':'FASA','edition':'SR3','source_pdf_sha256':SHA,'physical_pdf_pages':151}.items()), 'cd_contract_manifest_identity')
    transition(before,after,live)
    e = after[KEY]
    expect_entry = {'source':SID,'source_pdf_sha256':SHA,'exact_verified_input_manifest_blob':blob(git.read(MP,sp)),
                    'actual_verify_source':'source_pdf_hash_verified','record':RECORD,'path':PATH,'printed':[56,57],'pdf':[62,63],
                    'conflict_reference':{'printed':129,'pdf':135},'semantic_commit':sem,'semantic_blob':blob(raw),
                    'candidate_sha256':sha(raw),'immutable_sha256':plan['immutable_sha256'],'prewrite_archive_sha256':sha(pre),
                    'confirmation':'verified','new_global_contiguous_pages':0}
    registration(e, expect_entry)
    require(review.get('source') == SID and review.get('source_sha256') == SHA and review.get('verified_manifest_blob') == expect_entry['exact_verified_input_manifest_blob'] and
            review.get('source_verification') == 'source_pdf_hash_verified' and review.get('current_canonical_snapshot') == sp and
            exact(review.get('primary_printed'),[56,57]) and exact(review.get('conflict_printed'),[129]) and
            {62,63,135} <= set(review.get('original_images_reviewed_pdf',[])), 'cd_contract_original_review_pins')
    with tempfile.TemporaryDirectory() as d:
        t = Path(d)
        for n in ('ingestion_gate.py','connector_preflight.py'):
            (t/n).write_bytes(git.read('tools/ingestion/'+n))
        for n in PRE[:3]:
            (t/n).write_bytes(a[n])
        def call(*args):
            return load_json(subprocess.check_output([sys.executable,str(t/'ingestion_gate.py'),*map(str,args)]))
        require(exact(call('prepare',t/'baseline.yml',t/'candidate.yml',PATH,SID,SHA),plan) and
                exact(call('confirm',t/'plan.json',t/'candidate.yml',sem,blob(raw)),confirm), 'cd_contract_gate_recheck_failed')
    diagnostic = {'status':'consistent_original_contract_bytes','layout':LAYOUT,'semantic_commit':sem,'semantic_blob':blob(raw),
                  'index_commit':idx,'index_blob':blob(snapshot),'index_pointer':'/'+KEY,'semantic_parent':sp,'index_parent':ip,
                  'prewrite_sha256':sha(pre),'confirmed_sha256':sha(post),'baseline_sha256':sha(baseline),'candidate_sha256':sha(raw),
                  'original_review_sha256':sha(a['source-review.json']),'immutable_sha256':plan['immutable_sha256'],
                  'present_day_prepare_rechecked':True,'present_day_confirm_rechecked':True,'formal_acceptance':False,'global_pages_advanced':0}
    return record, diagnostic


def attest(att, diagnostic, inventory_reviewer, custodian):
    pins = {k:v for k,v in diagnostic.items() if k.endswith('sha256') or k in ('semantic_commit','semantic_blob','index_commit','index_blob','index_pointer')}
    expected = {'protocol':'sr3-cd-contract-review/v1','source':SID,'source_sha256':SHA,'edition':'SR3','catalog':'FASA7125','publisher':'FASA',
                'path':PATH,'record_id':RECORD,'printed_pages':'56-57','pdf_pages':'62-63','conflict_reference':{'printed':129,'pdf':135},
                'transaction':pins,'baseline_reviewed_independently':True,'candidate_reviewed_independently':True,'nested_text_reviewed':True,
                'historical_custody_and_chronology_reviewed':True,'all_changed_fields_reviewed':True,'distinct_source_variants_preserved':True}
    require(all(exact(att.get(k),v) for k,v in expected.items()) and isinstance(att.get('reviewer'),str) and att['reviewer'].strip() and
            att['reviewer'] not in (inventory_reviewer,custodian) and isinstance(att.get('original_review_locator'),str) and att['original_review_locator'].strip(), 'cd_contract_independent_custody_required')


def bind(git, source, path, transaction, inventory_reviewer, custodian, parse, artifact):
    require(path == PATH and transaction.get('layout') == LAYOUT and 'independent_attestation' in transaction, 'cd_contract_independent_custody_required')
    att = load_json(artifact(transaction['independent_attestation']))
    rec, diagnostic = verify(git,source,transaction,parse,artifact)
    attest(att,diagnostic,inventory_reviewer,custodian)
    diagnostic['status'] = 'consistent_independently_bound_contract'
    return rec, diagnostic
