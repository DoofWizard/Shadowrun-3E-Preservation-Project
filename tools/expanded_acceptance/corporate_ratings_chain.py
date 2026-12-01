"""Read-only FASA7125 ratings correction chain, both original revisions.

The older ungated import is not certified. Whole-book coverage and genuinely
independent editorial/custody evidence are still required.
"""
import copy
import subprocess
import sys
import tempfile
from pathlib import Path

from archive_adapter import blob, sha, load_json, require
from corporate_download_successor import root_archive, exact, parent
from corporate_ratings_receipt import SOURCE, PATH, RECORD, MP, SID, SHA, KEY, FOLIOS, PRE, POST, registrations, verify
from validator import Git

LAYOUT = 'cd-ratings-chain/v1'
CHAIN = (KEY, 'ratings_worked_examples_correction_2026_12_01')
PREDECESSOR = 'cf4ebceb60e3f2536c1bca04671d314f8df12aca'
FIRST_INDEX = '49902a0c8e1ed41b60891e882cfc95b54b18f319'
SCOPE = 'Shadowrun Third Edition, FASA Corporation, Corporate Download (FASA7125), 1999; fictional tabletop RPG'
GROUPS = ('contact_knowledge','publicity','efficiency','black_ops','security')
EXAMPLES = tuple('printed_p'+('123' if g=='security' else '122')+'_'+g for g in GROUPS)


def scope(source, path):
    return path == PATH and isinstance(source,dict) and all(k in source and exact(source[k],v) for k,v in SOURCE.items())


def validate_revision_list(revisions):
    require(isinstance(revisions,list) and len(revisions)==2, 'ratings_two_original_revisions_required')
    for k,r in zip(CHAIN,revisions):
        require(isinstance(r,dict) and set(r)=={'registration_key','prewrite_archive','confirmed_archive'} and r['registration_key']==k,
                'ratings_original_revision_order')


def transition(before, after, live):
    require(CHAIN[0] in before and CHAIN[1] not in before and CHAIN[1] in after and
            all(k in live for k in CHAIN), 'ratings_successor_registration_required')
    require(exact(before,{k:v for k,v in after.items() if k!=CHAIN[1]}), 'ratings_successor_not_append_only')
    require(exact(registrations(before),[before[CHAIN[0]]]) and
            exact(registrations(after),[after[k] for k in CHAIN]) and
            exact(registrations(live),[live[k] for k in CHAIN]) and
            all(exact(after[k],live[k]) for k in CHAIN), 'ratings_successor_registration_changed_or_duplicate')


def example_delta(prior, record):
    retained=copy.deepcopy(record)
    examples=retained['data']['source_examples']
    for group,key in zip(GROUPS,EXAMPLES):
        row=examples.pop(key)
        printed=123 if group=='security' else 122
        require(isinstance(row,dict) and exact(row.get('printed_page'),printed) and exact(row.get('pdf_page'),printed+6) and
                row.get('scope')==('worked example only; not a general reduction formula' if group=='security' else 'worked example only'),
                'ratings_example_scope')
    require(exact(prior,retained), 'ratings_unrelated_canonical_change')


def verify_chain(git, source, revisions, parse, artifact):
    require(scope(source,PATH), 'ratings_layout_or_source_mismatch')
    validate_revision_list(revisions)
    require(git.run('rev-parse','--is-shallow-repository').strip()==b'false','ratings_full_history_required')
    first,second=revisions
    p1,q1=(artifact(first[k]) for k in ('prewrite_archive','confirmed_archive'))
    # Authenticate the original first correction at its immutable index head,
    # not the now-superseded record at live main. Current gates must match.
    git.ancestor(FIRST_INDEX,git.head)
    historical=Git(git.root,FIRST_INDEX)
    for name in ('ingestion_gate.py','connector_preflight.py'):
        path='tools/ingestion/'+name
        require(git.read(path)==historical.read(path),'ratings_gate_dependency_changed')
    d1=verify(historical,p1,q1,first['prewrite_archive']['sha256'],first['confirmed_archive']['sha256'])
    git.changed(PATH,PREDECESSOR);git.ancestor(PREDECESSOR,d1['semantic_parent'])
    prior_legacy=git.read(PATH,PREDECESSOR); legacy=parse(prior_legacy)
    require(blob(prior_legacy)==d1['prior_blob'] and prior_legacy==git.read(PATH,d1['semantic_parent']) and
            legacy.get('id')==RECORD and legacy.get('source')==SID and legacy.get('printed_pages')=='119-125' and legacy.get('pdf_pages')=='125-131' and
            'content_class' not in legacy and 'edition_scope' not in legacy,'ratings_legacy_predecessor_identity')
    require(not git.run('log','--full-history','--format=%H','-G','corporate-download-ratings',d1['semantic_parent'],'--',MP).strip(),
            'ratings_predecessor_manifest_history_requires_review')
    a1=root_archive(p1,PRE);d1.update(registration_key=CHAIN[0],predecessor_commit=PREDECESSOR,index_parent=d1['semantic_commit'],immutable_sha256=load_json(a1['plan.json'])['immutable_sha256'])
    p2,q2=(artifact(second[k]) for k in ('prewrite_archive','confirmed_archive'))
    a,b=root_archive(p2,PRE),root_archive(q2,POST)
    require(all(a[n]==b[n] for n in PRE),'ratings_successor_prewrite_changed')
    raw,baseline,snap=a['candidate.yml'],a['baseline.yml'],b['indexed-manifest.yml']
    record,review=parse(raw),load_json(a['source-review.json'])
    plan,confirm,receipt=(load_json(b[n]) for n in ('plan.json','confirmation.json','index-readback.json'))
    sem,idx=confirm['commit_sha'],receipt['index_commit']
    ident={'id':RECORD,'source':SID,'printed_pages':'119-125','pdf_pages':'125-131','edition_scope':SCOPE,'content_class':['rule_exact']}
    require(all(exact(record.get(k),v) for k,v in ident.items()),'ratings_successor_record_identity')
    pins={'protocol':'sr3-gate/v1','status':'preflighted','path':PATH,'source':SID,'pdf_sha256':SHA,'record_id':RECORD,
          'printed_pages':'119-125','pdf_pages':'125-131','candidate_sha256':sha(raw),'expected_blob_sha':blob(raw)}
    require(all(exact(plan.get(k),v) for k,v in pins.items()) and exact(confirm,{**plan,'status':'verified','commit_sha':sem,'readback_blob_sha':blob(raw)}),'ratings_successor_gate_receipt')
    expected_receipt={'semantic_commit':sem,'semantic_blob':blob(raw),'semantic_readback_bytes':len(raw),'index_commit':idx,'index_blob':blob(snap),
                      'index_readback_bytes':len(snap),'actual_readback_exact':True,'index_sha256':sha(snap),'live_record_blob':blob(raw),
                      'live_manifest_blob':blob(snap),'registration':'/'+CHAIN[1]}
    require(set(receipt)==set(expected_receipt)|{'observed_utc'} and all(exact(receipt[k],v) for k,v in expected_receipt.items()) and
            isinstance(receipt['observed_utc'],str) and receipt['observed_utc'].strip(),'ratings_successor_index_receipt')
    git.changed(PATH,sem);git.changed(MP,idx);sp,ip=parent(git,sem),parent(git,idx)
    git.ancestor(FIRST_INDEX,sp);git.ancestor(sem,ip);git.ancestor(idx,git.head)
    require(git.run('rev-list','--full-history',git.head,'--',PATH).decode().split()==[sem,d1['semantic_commit'],PREDECESSOR],
            'ratings_unreviewed_record_history')
    require(a['prior-ratings.yml']==a1['candidate.yml']==git.read(PATH,sp) and blob(a['prior-ratings.yml'])==d1['semantic_blob'],
            'ratings_successor_predecessor_bytes')
    require(raw==git.read(PATH,sem)==git.read(PATH,ip)==git.read(PATH,idx)==git.read(PATH) and
            a['verified-input-manifest.yml']==git.read(MP,sp)==git.read(MP,ip) and snap==git.read(MP,idx),
            'ratings_successor_actual_git_bytes')
    before,after,live=map(parse,(a['verified-input-manifest.yml'],snap,git.read(MP)))
    for doc in (before,after,live):
        require(all(exact(doc.get(k),v) for k,v in {'id':SID,'catalog_number':'FASA7125','publisher':'FASA','edition':'SR3','source_pdf_sha256':SHA,'physical_pdf_pages':151}.items()),'ratings_manifest_identity')
    transition(before,after,live)
    e=after[CHAIN[1]];expected={'source':SID,'source_pdf_sha256':SHA,'exact_verified_input_manifest_blob':blob(a['verified-input-manifest.yml']),
        'actual_verify_source':'source_pdf_hash_verified','record':RECORD,'path':PATH,'printed':[122,123],'pdf':[128,129],
        'prior_blob':d1['semantic_blob'],'semantic_commit':sem,'semantic_blob':blob(raw),'candidate_sha256':sha(raw),
        'immutable_sha256':plan['immutable_sha256'],'prewrite_archive_sha256':sha(p2),'confirmation':'verified','new_global_contiguous_pages':0,
        'newly_confirmed_example_groups':list(GROUPS)}
    require(set(e)==set(expected)|{'disposition'} and all(exact(e[k],v) for k,v in expected.items()) and isinstance(e['disposition'],str) and e['disposition'].strip(),'ratings_successor_registration_pins')
    require(all(exact(review.get(k),v) for k,v in {'source':SID,'source_sha256':SHA,'source_verification':'source_pdf_hash_verified',
        'input_manifest_blob':expected['exact_verified_input_manifest_blob'],'prior_blob':d1['semantic_blob'],'printed_pages':[122,123],'pdf_pages':[128,129]}.items()),'ratings_successor_original_review_pins')
    example_delta(parse(a['prior-ratings.yml']),record)
    with tempfile.TemporaryDirectory() as d:
        t=Path(d)
        for n in ('ingestion_gate.py','connector_preflight.py'):(t/n).write_bytes(git.read('tools/ingestion/'+n))
        for n in PRE[:3]:(t/n).write_bytes(a[n])
        def gate(*args):return load_json(subprocess.check_output([sys.executable,str(t/'ingestion_gate.py'),*map(str,args)]))
        require(exact(gate('prepare',t/'baseline.yml',t/'candidate.yml',PATH,SID,SHA),plan) and
                exact(gate('confirm',t/'plan.json',t/'candidate.yml',sem,blob(raw)),confirm),'ratings_successor_gate_recheck')
    keys=('registration_key','semantic_commit','semantic_blob','semantic_parent','index_commit','index_blob','index_parent','index_pointer',
          'prewrite_sha256','confirmed_sha256','baseline_sha256','candidate_sha256','original_review_sha256','immutable_sha256','predecessor_commit','prior_blob')
    first_history={k:d1[k] for k in keys}
    second_history=dict(registration_key=CHAIN[1],semantic_commit=sem,semantic_blob=blob(raw),semantic_parent=sp,index_commit=idx,index_blob=blob(snap),
        index_parent=ip,index_pointer='/'+CHAIN[1],prewrite_sha256=sha(p2),confirmed_sha256=sha(q2),baseline_sha256=sha(baseline),candidate_sha256=sha(raw),
        original_review_sha256=sha(a['source-review.json']),immutable_sha256=plan['immutable_sha256'],predecessor_commit=d1['semantic_commit'],prior_blob=d1['semantic_blob'])
    return record,{'status':'consistent_original_ratings_chain_bytes','layout':LAYOUT,'revisions':[first_history,second_history],
        'present_day_prepare_rechecked':True,'present_day_confirm_rechecked':True,'legacy_predecessor_certified':False,'independent_custody_verified':False,
        'formal_acceptance':False,'global_pages_advanced':0}


def attest(att, history, inventory_reviewer, custodian):
    expected={'protocol':'sr3-cd-ratings-chain-review/v1','source':SID,'source_sha256':SHA,'edition':'SR3','catalog':'FASA7125','publisher':'FASA',
        'path':PATH,'record_id':RECORD,'printed_pages':'119-125','pdf_pages':'125-131','printed_to_pdf':FOLIOS,'unnumbered_illustration_pdf':127,
        'revisions':history,'baseline_reviewed_independently':True,'candidate_reviewed_independently':True,'nested_text_reviewed':True,
        'historical_custody_and_chronology_reviewed':True,'all_changed_fields_reviewed':True,'legacy_predecessor_scope_reviewed':True,
        'legacy_predecessor_not_certified':True,'same_edition_confirmed':True,'current_source_local_version_controls':True,'original_discrepancies_preserved':True}
    names=[inventory_reviewer,custodian,att.get('reviewer') if isinstance(att,dict) else None]
    require(isinstance(att,dict) and all(k in att and exact(att[k],v) for k,v in expected.items()) and all(isinstance(n,str) and n.strip() for n in names) and
        len({n.strip().casefold() for n in names})==3 and isinstance(att.get('original_review_locator'),str) and att['original_review_locator'].strip(),
        'ratings_chain_independent_custody_and_predecessor_review_required')


def bind_chain(git,source,path,transaction,inventory_reviewer,custodian,parse,artifact):
    require(scope(source,path) and transaction.get('layout')==LAYOUT,'ratings_layout_or_source_mismatch')
    require('independent_attestation' in transaction,'ratings_chain_independent_custody_and_predecessor_review_required')
    att=load_json(artifact(transaction['independent_attestation']))
    record,d=verify_chain(git,source,transaction['revisions'],parse,artifact)
    attest(att,d['revisions'],inventory_reviewer,custodian)
    d['status']='consistent_independently_bound_ratings_chain';d['independent_custody_verified']=True
    return record,d
