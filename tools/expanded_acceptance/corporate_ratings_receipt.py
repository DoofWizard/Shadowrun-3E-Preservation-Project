"""Read-only diagnostic for the original FASA7125 ratings correction ZIP pair.

Requires independently pinned Git and archive bytes. Consistency is not custody,
complete original-page review, or formal acceptance. No repository writes.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from archive_adapter import blob, sha, load_json, require
from corporate_download_binding import SOURCE, RATINGS as PATH
from corporate_download_successor import root_archive, exact, parent
from validator import Git, parse

MP = SOURCE['manifest']
SID = SOURCE['id']
SHA = SOURCE['sha256']
RECORD = 'rule.corporate.corporate-download-ratings'
KEY = 'ratings_original_field_correction_2026_11_29'
PRE = ('baseline.yml', 'candidate.yml', 'plan.json', 'source-review.json',
       'prior-ratings.yml', 'verified-input-manifest.yml')
POST = PRE + ('confirmation.json', 'indexed-manifest.yml', 'index-readback.json')
FOLIOS = {'119':125, '120':126, '122':128, '123':129, '124':130, '125':131}


def registrations(doc, ancestors=frozenset()):
    if not isinstance(doc, (dict, list)):
        return []
    require(id(doc) not in ancestors, 'ratings_cyclic_manifest')
    ancestors = ancestors | {id(doc)}
    out = []
    if isinstance(doc, dict):
        if (any(doc.get(k) == RECORD for k in ('record','id','record_id')) or
                any(doc.get(k) == PATH for k in ('path','record_path'))):
            out.append(doc)
        children = doc.values()
    else:
        children = doc
    for child in children:
        out.extend(registrations(child, ancestors))
    return out


def transition(before, after, live):
    require(KEY not in before and KEY in after and KEY in live and
            exact(before, {k:v for k,v in after.items() if k != KEY}), 'ratings_not_append_only')
    require(not registrations(before) and exact(registrations(after), [after[KEY]]) and
            exact(registrations(live), [live[KEY]]) and exact(after[KEY], live[KEY]),
            'ratings_registration_changed_or_duplicate')


def verify(git, pre, post, pre_sha, post_sha):
    require(sha(pre) == pre_sha and sha(post) == post_sha, 'ratings_archive_pin_mismatch')
    require(git.run('rev-parse','--is-shallow-repository').strip() == b'false', 'ratings_full_history_required')
    a, b = root_archive(pre, PRE), root_archive(post, POST)
    require(all(a[n] == b[n] for n in PRE), 'ratings_prewrite_changed')
    raw, snap = a['candidate.yml'], b['indexed-manifest.yml']
    rec, review = parse(raw), load_json(a['source-review.json'])
    plan, confirm, receipt = (load_json(b[n]) for n in ('plan.json','confirmation.json','index-readback.json'))
    sem, idx = confirm['commit_sha'], receipt['index_commit']
    identity = {'id':RECORD, 'source':SID, 'printed_pages':'119-125', 'pdf_pages':'125-131',
                'edition_scope':'Shadowrun Third Edition, FASA Corporation, Corporate Download (FASA7125), 1999; fictional tabletop RPG',
                'content_class':['rule_exact']}
    require(all(exact(rec.get(k),v) for k,v in identity.items()), 'ratings_record_identity')
    pins = {'protocol':'sr3-gate/v1','status':'preflighted','path':PATH,'source':SID,'pdf_sha256':SHA,
            'record_id':RECORD,'printed_pages':'119-125','pdf_pages':'125-131',
            'candidate_sha256':sha(raw),'expected_blob_sha':blob(raw)}
    require(all(exact(plan.get(k),v) for k,v in pins.items()) and
            exact(confirm,{**plan,'status':'verified','commit_sha':sem,'readback_blob_sha':blob(raw)}), 'ratings_gate_receipt_mismatch')
    expected_receipt = {'semantic_commit':sem,'semantic_blob':blob(raw),'semantic_readback_bytes':len(raw),
                        'index_commit':idx,'index_blob':blob(snap),'index_readback_bytes':len(snap),
                        'actual_readback_exact':True,'index_sha256':sha(snap)}
    require(exact(receipt,expected_receipt), 'ratings_index_receipt_mismatch')
    git.changed(PATH,sem); git.changed(MP,idx)
    sp, ip = parent(git,sem), parent(git,idx)
    git.ancestor(idx,git.head)
    require(ip == sem and git.read(PATH,sp) == a['prior-ratings.yml'] and a['prior-ratings.yml'] != raw and
            git.read(MP,sp) == git.read(MP,ip) == a['verified-input-manifest.yml'], 'ratings_predecessor_mismatch')
    require(git.read(PATH,sem) == git.read(PATH,idx) == git.read(PATH) == raw and git.read(MP,idx) == snap and
            git.run('rev-list','--full-history',f'{sem}..{git.head}','--',PATH).strip() == b'', 'ratings_exact_git_bytes_required')
    before, after, live = parse(a['verified-input-manifest.yml']), parse(snap), parse(git.read(MP))
    for doc in (before,after,live):
        require(all(exact(doc.get(k),v) for k,v in {'id':SID,'catalog_number':'FASA7125','publisher':'FASA','edition':'SR3',
                    'source_pdf_sha256':SHA,'physical_pdf_pages':151}.items()), 'ratings_manifest_identity')
    transition(before,after,live)
    e = after[KEY]
    expected = {'source':SID,'source_pdf_sha256':SHA,'exact_verified_input_manifest_blob':blob(a['verified-input-manifest.yml']),
                'actual_verify_source':'source_pdf_hash_verified','record':RECORD,'path':PATH,'printed':[119,125],'pdf':[125,131],
                'confirmed_printed_to_pdf':FOLIOS,'unnumbered_illustration_pdf':127,'prior_blob':blob(a['prior-ratings.yml']),
                'semantic_commit':sem,'semantic_blob':blob(raw),'candidate_sha256':sha(raw),'immutable_sha256':plan['immutable_sha256'],
                'prewrite_archive_sha256':sha(pre),'confirmation':'verified','new_global_contiguous_pages':0,
                'newly_confirmed_intelligence_modifier_rows':19,'corrected_existing_procedure_clauses':5,
                'additional_original_mechanics':['attribute_application','asset_classification','ratings_cycle_qualifications','source_examples'],
                'preserved_numeric_table_fields':240}
    require(set(e) == set(expected)|{'disposition'} and all(exact(e[k],v) for k,v in expected.items()) and
            isinstance(e['disposition'],str) and e['disposition'].strip(), 'ratings_registration_mismatch')
    review_pins = {'source':SID,'source_sha256':SHA,'input_manifest_blob':expected['exact_verified_input_manifest_blob'],
                   'source_verification':'source_pdf_hash_verified','actual_pdf_pages_reviewed':list(range(125,132)),
                   'printed_folios':list(map(int,FOLIOS)),'unnumbered_illustration_pdf':127,'prior_blob':expected['prior_blob']}
    require(all(exact(review.get(k),v) for k,v in review_pins.items()), 'ratings_original_review_pins')
    with tempfile.TemporaryDirectory() as d:
        t = Path(d)
        for n in ('ingestion_gate.py','connector_preflight.py'):
            (t/n).write_bytes(git.read('tools/ingestion/'+n))
        for n in PRE[:3]:
            (t/n).write_bytes(a[n])
        def call(*args):
            return load_json(subprocess.check_output([sys.executable,str(t/'ingestion_gate.py'),*map(str,args)]))
        require(exact(call('prepare',t/'baseline.yml',t/'candidate.yml',PATH,SID,SHA),plan) and
                exact(call('confirm',t/'plan.json',t/'candidate.yml',sem,blob(raw)),confirm), 'ratings_gate_recheck_failed')
    return {'status':'consistent_original_ratings_bytes','head':git.head,'semantic_commit':sem,'semantic_blob':blob(raw),
            'index_commit':idx,'index_blob':blob(snap),'index_pointer':'/'+KEY,'semantic_parent':sp,
            'prior_blob':expected['prior_blob'],'prewrite_sha256':pre_sha,'confirmed_sha256':post_sha,
            'baseline_sha256':sha(a['baseline.yml']),'candidate_sha256':sha(raw),'original_review_sha256':sha(a['source-review.json']),
            'present_day_prepare_rechecked':True,'present_day_confirm_rechecked':True,
            'independent_custody_verified':False,'formal_acceptance':False,'global_pages_advanced':0}
