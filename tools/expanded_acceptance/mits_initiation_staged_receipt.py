"""Read-only acceptance of the observed FASA7907 p58 initiation revision history.

The first import is legacy, not an accepted predecessor. This exact staged
archive adapter never substitutes for original source coverage or custody.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from index_transition import verify as transition, _registrations
from mits_compact_receipt import SOURCE, SOURCE_SHA, MANIFEST, blob, sha, exact, load, parse, need
from mits_elemental_acceptance import IDENTITY, LIST, append_only, parent, pointer
from mits_spirit_staged_receipt import archive

LAYOUT = 'mits-initiation-staged/v1'
PATH = 'rules/magic/initiation-benefits.yml'
RID = 'rule.magic.initiation-benefits'
PRIOR = 'ef70bb5dc75e4ab1e736b197756e5aaee8a68485'
SEMANTIC = 'bc8d22b96adb87027af463968e594db5cddbaafd'
INDEX = 'f00c978580675416c39b35ea18d8918cb076bf0f'
REVIEW_HEAD = '9f22d7e9fc7d93089d72620f656d579f46bd0907'
PRIOR_BLOB = 'bbc890cc663156260431347037e49ffc943fb119'
PROCEDURE = 'procedures/magic/initiation.yml'
PROCEDURE_BLOB = 'f5d434086ea3063180fedfc21d1fd103f09d606c'
AUDIT = '10f4795201502e46ab84bf0093c9fffd3d8abb02'
PRE = {'review.json','baseline.yml','stage.json','candidate.yml','journal/baseline.yml','journal/plan.json','journal/candidate.yml'}
POST = PRE | {'index-addition.yml','index.json','confirm.json','source-verify-after.json','manifest-candidate.yml'}


def scope(source, path):
    return path == PATH and isinstance(source,dict) and all(k in source and exact(source[k],v) for k,v in IDENTITY.items())


def check_archives(pre, post, pre_sha, post_sha):
    a,b = archive(pre,pre_sha,PRE),archive(post,post_sha,POST)
    need(all(a[n]==b[n] for n in PRE), 'mits_initiation_prewrite_changed')
    need(all(a[n]==a['journal/'+n] for n in ('baseline.yml','candidate.yml')), 'mits_initiation_duplicate_member_mismatch')
    base,raw = a['baseline.yml'],a['candidate.yml']; record = parse(raw)
    need(all(exact(record.get(k),v) for k,v in {'id':RID,'source':SOURCE,'printed_pages':'58','pdf_pages':'59','edition_scope':'SR3','content_class':['rule_exact']}.items()), 'mits_initiation_record_identity')
    plan,confirm = load(a['journal/plan.json']),load(b['confirm.json'])
    expected = {'protocol':'sr3-gate/v1','status':'preflighted','source':SOURCE,'pdf_sha256':SOURCE_SHA,'path':PATH,'record_id':RID,'printed_pages':'58','pdf_pages':'59','candidate_sha256':sha(raw),'expected_blob_sha':blob(raw)}
    need(all(exact(plan.get(k),v) for k,v in expected.items()) and isinstance(plan.get('immutable_sha256'),str) and re.fullmatch('[0-9a-f]{64}',plan['immutable_sha256']), 'mits_initiation_plan_mismatch')
    need(exact(confirm,{**plan,'status':'verified','commit_sha':SEMANTIC,'readback_blob_sha':blob(raw)}), 'mits_initiation_confirm_mismatch')
    stage = load(a['stage.json'])
    need(exact(stage,{'baseline_sha256':sha(base),'journal':'initiation/journal','plan':plan,'status':'staged'}), 'mits_initiation_stage_mismatch')
    review = load(a['review.json'])
    need(all(exact(review.get(k),v) for k,v in {'source':'FASA7907 Magic in the Shadows, FASA Corporation, SR3','source_sha256':SOURCE_SHA,'source_verify':'source_pdf_hash_verified','observed_repository_commit':REVIEW_HEAD,'prior_blob':PRIOR_BLOB,'reviewed_printed_pages':[58],'reviewed_pdf_pages':[59]}.items()) and all(isinstance(review.get(k),str) and review[k].strip() for k in ('review_method','editorial_review')), 'mits_initiation_original_review_scope')
    comparison = review.get('comparison',{})
    need(all(exact(comparison.get(k),v) for k,v in {'existing_detailed_procedure':PROCEDURE,'procedure_blob':PROCEDURE_BLOB,'unique_new_corpus_mechanics':0,'active_rule_correction':1}.items()), 'mits_initiation_original_comparison_scope')
    need(exact(load(b['source-verify-after.json']),{'page_images_review':'still_required_independently','sha256':SOURCE_SHA,'source':SOURCE,'status':'source_pdf_hash_verified'}), 'mits_initiation_source_verify_receipt')
    snap=b['manifest-candidate.yml']; receipt=load(b['index.json']); key='/'+LIST+'/502'
    expected_receipt={'status':'verified_indexed','commit':INDEX,'blob':blob(snap),'exact_connector_readback':True,'prior_manifest_blob':receipt.get('prior_manifest_blob'),'registration_pointer':key,'semantic_commit':SEMANTIC,'semantic_blob':blob(raw),'manifest_bytes':len(snap),'semantic_readback_blob_matches_prepared':True}
    need(exact(receipt,expected_receipt) and isinstance(receipt['prior_manifest_blob'],str) and re.fullmatch('[0-9a-f]{40}',receipt['prior_manifest_blob']), 'mits_initiation_index_receipt')
    row={'section':'Active initiation benefits signature attempt and Astral Pool qualification','path':PATH,'record_id':RID,'range_printed':[58,58],'range_pdf':[59,59],'gate':'verified','commit':SEMANTIC,'blob':blob(raw),'candidate_sha256':sha(raw),'immutable_sha256':plan['immutable_sha256'],'source_sha256':SOURCE_SHA,'original_image_review':'complete_for_record','prior_blob':PRIOR_BLOB,'global_page_credit':0}
    need(exact(parse(b['index-addition.yml']),[row]) and exact(pointer(parse(snap),key),row), 'mits_initiation_index_addition')
    return a,b,record,row,plan,confirm,review,receipt


def verify_history(git,source,path,pre,post,pre_sha,post_sha):
    need(scope(source,path), 'mits_initiation_scope_mismatch')
    a,b,record,row,plan,confirm,review,receipt=check_archives(pre,post,pre_sha,post_sha)
    need(git.run('rev-parse','--is-shallow-repository').strip()==b'false', 'mits_initiation_full_history_required')
    for p,c in ((PATH,PRIOR),(PATH,SEMANTIC),(MANIFEST,INDEX)): git.changed(p,c)
    for old,new in ((PRIOR,REVIEW_HEAD),(REVIEW_HEAD,SEMANTIC),(SEMANTIC,INDEX),(INDEX,git.head)): git.ancestor(old,new)
    need(git.run('rev-list','--full-history',git.head,'--',PATH).decode().split()==[SEMANTIC,PRIOR], 'mits_initiation_unreviewed_path_revision')
    need(parent(git,INDEX)==SEMANTIC, 'mits_initiation_index_not_direct_successor')
    prior=git.read(PATH,PRIOR)
    need(prior==git.read(PATH,REVIEW_HEAD)==git.read(PATH,parent(git,SEMANTIC)) and blob(prior)==PRIOR_BLOB, 'mits_initiation_prior_record_bytes')
    legacy=parse(prior)
    need(legacy.get('id')==RID and legacy.get('effective',{}).get('source')==SOURCE and legacy.get('sources') and all(x.get('source')==SOURCE for x in legacy['sources']), 'mits_initiation_legacy_source_scope')
    need(blob(git.read(PROCEDURE,REVIEW_HEAD))==blob(git.read(PROCEDURE))==PROCEDURE_BLOB, 'mits_initiation_detailed_procedure_changed')
    raw=a['candidate.yml']; snap=b['manifest-candidate.yml']; old_raw=git.read(MANIFEST,SEMANTIC)
    need(raw==git.read(PATH,SEMANTIC)==git.read(PATH) and snap==git.read(MANIFEST,INDEX) and blob(old_raw)==receipt['prior_manifest_blob'], 'mits_initiation_historical_or_current_bytes')
    old,new,live=map(parse,(old_raw,snap,git.read(MANIFEST)))
    for m in (old,new,live):
        need(all(exact(m.get(k),v) for k,v in {'id':SOURCE,'source_pdf_sha256':SOURCE_SHA,'catalog_number':'FASA7907','edition':'SR3','publisher':'FASA Corporation'}.items()), 'mits_initiation_manifest_source_identity')
    key=receipt['registration_pointer']; append_only(old,new,key)
    need(exact(pointer(new,key),row) and exact(pointer(live,key),row), 'mits_initiation_registration_changed')
    identity=(RID,PATH,SEMANTIC,blob(raw)); t=transition(git,MANIFEST,INDEX,key,identity,parse,pointer,blob)
    need(t['prior_same_record_registrations']==0 and list(_registrations(live,identity))==[(identity,'verified')], 'mits_initiation_prior_or_duplicate_registration')
    hits=git.run('log','--full-history','--format=%H','-G',re.escape(PATH)+'|'+re.escape(RID),git.head,'--',MANIFEST).decode().split()
    need(hits==[AUDIT,INDEX], 'mits_initiation_unreviewed_manifest_history')
    with tempfile.TemporaryDirectory() as d:
        q=Path(d)
        for n in ('ingestion_gate.py','connector_preflight.py'): (q/n).write_bytes(git.read('tools/ingestion/'+n))
        for n in ('baseline.yml','candidate.yml','plan.json'): (q/n).write_bytes(a['journal/'+n])
        def gate(*args): return load(subprocess.check_output([sys.executable,str(q/'ingestion_gate.py'),*map(str,args)]))
        need(exact(gate('prepare',q/'baseline.yml',q/'candidate.yml',PATH,SOURCE,SOURCE_SHA),plan),'mits_initiation_prepare_recheck')
        need(exact(gate('confirm',q/'plan.json',q/'candidate.yml',SEMANTIC,identity[3]),confirm),'mits_initiation_confirm_recheck')
    history={'path':PATH,'record_id':RID,'predecessor_commit':PRIOR,'predecessor_blob':blob(prior),'semantic_commit':SEMANTIC,'semantic_blob':identity[3],'index_commit':INDEX,'index_blob':blob(snap),'parent_manifest_blob':blob(old_raw),'index_pointer':key,'baseline_sha256':sha(a['baseline.yml']),'candidate_sha256':sha(raw),'review_sha256':sha(a['review.json']),'prewrite_sha256':pre_sha,'confirmed_sha256':post_sha,'detailed_procedure_blob':PROCEDURE_BLOB}
    return record,{'status':'BLOCKED','reason':'independent_custody_and_original_inventory_required','history':history,'transition':t,'present_day_prepare_rechecked':True,'present_day_confirm_rechecked':True,'legacy_predecessor_accepted':False,'formal_acceptance':False,'global_pages_advanced':0}


def verify_attestation(att,history,inventory_reviewer,custodian):
    expected={'protocol':'sr3-mits-initiation-staged-review/v1','source':SOURCE,'source_sha256':SOURCE_SHA,'edition':'SR3','catalog':'FASA7907','publisher':'FASA Corporation','history':history,'baseline_reviewed_independently':True,'candidate_reviewed_independently':True,'nested_text_reviewed':True,'all_changed_fields_reviewed':True,'historical_custody_and_chronology_reviewed':True,'legacy_predecessor_scope_reviewed':True,'legacy_predecessor_not_certified':True,'detailed_procedure_equivalence_reviewed':True,'same_edition_confirmed':True,'current_controls':True}
    need(isinstance(att,dict) and all(k in att and exact(att[k],v) for k,v in expected.items()) and isinstance(inventory_reviewer,str) and inventory_reviewer.strip() and isinstance(custodian,str) and custodian.strip() and inventory_reviewer.strip().casefold()!=custodian.strip().casefold() and isinstance(att.get('reviewer'),str) and att['reviewer'].strip() and att['reviewer'].strip().casefold() not in (inventory_reviewer.strip().casefold(),custodian.strip().casefold()) and isinstance(att.get('original_review_locator'),str) and att['original_review_locator'].strip(), 'mits_initiation_independent_custody_and_predecessor_review_required')


def bind(git,source,path,transaction,inventory_reviewer,custodian,artifact):
    need(scope(source,path) and transaction.get('layout')==LAYOUT, 'mits_initiation_layout_or_source_mismatch')
    need('independent_attestation' in transaction, 'mits_initiation_independent_custody_and_predecessor_review_required')
    att=load(artifact(transaction['independent_attestation'])); pre,post=transaction['prewrite_archive'],transaction['confirmed_archive']
    record,d=verify_history(git,source,path,artifact(pre),artifact(post),pre['sha256'],post['sha256'])
    verify_attestation(att,d['history'],inventory_reviewer,custodian)
    d['status']='consistent_independently_bound_initiation_history';d['layout']=LAYOUT;d.pop('reason',None)
    return record,d
