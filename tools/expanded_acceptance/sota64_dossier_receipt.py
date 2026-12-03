"""Exact original SOTA2064 Dossier replacement receipt; read-only.

This narrow adapter does not attest original editorial independence, archive
custody chronology, predecessor original receipt, or source acceptance.
"""
import copy
import io
import json
import zipfile

from inline_index_receipt import artifact, blob, digest, pairs, require
from r3r_recent_index_receipts import typed

PATH = 'options/character-creation/sota64-espionage-edges-flaws-p32-33.yml'
RID = 'option.character-creation.sota64-espionage-edges-flaws-p32-33'
MANIFEST = 'sources/manifests/StateOfTheArt2064.yml'
SOURCE = 'source.fanpro-25004'
PDF_SHA = 'b74cb698dd52ae232883b7fab8b66f4986b6bb996f5982b370aee3a445d86758'
NOTE = 'dossier_enemy_scope_reconciliation_2026_12_02'
FIELD = '/data/options/dossier_on_file/enemy_rules_if_used/enemy_overall_rating'
SC, SB = '0d63393570fa28f44cba135811689fb0e9e3998b', '1335fe93acb907844f7f86d1af743b0abe493839'
IC, IB = '876e9c71dcc236e2b80c4476dd31a785317500b6', '19d3fc969675810642a1a93ffce18ab7fada9143'
PC, PB = '7e3735d2a6b613fe451096d1c1bcc5ee3699212c', 'eea592fcf5b14ce9d18d3d41d8408dc5739091ef'
PRE = '2166a466ef326ff9d43ea8aa49c49a6d7e6d8e850c9da6bc101f1aecb4548361'
READBACK = 'f144e425dd2ca5ace26803e9f92deccc3d3f16c79d4fb9e4de0984ccc8a1ae51'
CONFIRM = '8844a8c8a6fdb77820431f9451db2a9f4907f53823bfc88849127ba59d32ffb6'
SNAPSHOT = '589c14ababd7a26f2ade7e029cb77e1cb2fb17dd7363480e28b784b372657b21'


def applies(confirm):
    return isinstance(confirm, dict) and confirm.get('path') == PATH and confirm.get('commit_sha') == SC


def verify(git, receipt, receipt_raw, snapshot, transaction, transition, parse, ptr):
    c = transaction['confirm']
    require(applies(c) and all(typed(c.get(k), v) for k, v in {
        'protocol':'sr3-gate/v1', 'status':'verified', 'source':SOURCE,
        'pdf_sha256':PDF_SHA, 'record_id':RID, 'printed_pages':'32-33',
        'pdf_pages':'33-34', 'expected_blob_sha':SB, 'readback_blob_sha':SB}.items()), 'sota64_dossier_confirm_scope')
    expected = {'semantic_commit':SC,'semantic_blob':SB,'semantic_exact_bytes':True,
                'index_commit':IC,'index_blob':IB,'index_exact_bytes':True,
                'independent_connector_git_blob_calculation':True,'new_global_contiguous_pages':0}
    require(digest(receipt_raw)==READBACK and typed(json.loads(receipt_raw,object_pairs_hook=pairs),receipt)
            and typed(receipt,expected), 'sota64_dossier_original_receipt')
    require(digest(snapshot)==SNAPSHOT and blob(snapshot)==IB and snapshot==git.read(MANIFEST,IC)
            and transaction.get('index_commit')==IC, 'sota64_dossier_snapshot')
    require(typed(json.loads(artifact(transaction['historical_confirm_artifact']),object_pairs_hook=pairs),c)
            and digest(artifact(transaction['historical_confirm_artifact']))==CONFIRM, 'sota64_dossier_original_confirm')
    pointer=transition['index_pointer']
    from index_transition import verify as actual_transition
    tr=actual_transition(git,MANIFEST,IC,pointer,(RID,PATH,SC,SB),parse,ptr,blob)
    require(typed(tr,transition) and tr['index_parent']==SC and typed(tr['prior_same_record_registrations'],1), 'sota64_dossier_actual_transition')
    before_raw=git.read(MANIFEST,SC); before,after,live=map(parse,(before_raw,snapshot,git.read(MANIFEST)))
    source_identity={'id':SOURCE,'source_pdf_sha256':PDF_SHA,'catalog_number':'FanPro25004','publisher':'FanPro','edition':'SR3','physical_pdf_pages':170}
    require(all(all(typed(d.get(k),v) for k,v in source_identity.items()) for d in (before,after,live)), 'sota64_dossier_source_identity')
    entry={'id':RID,'path':PATH,'range_printed':[32,33],'range_pdf':[33,34],'content_class':'character_option','commit':SC,'blob':SB,'gate':'verified','contiguous_advance':False}
    old={**entry,'commit':PC,'blob':PB}
    require(typed(ptr(before,pointer),old) and typed(ptr(after,pointer),entry), 'sota64_dossier_registration')
    regs='verified_semantic_records'
    for doc,e in ((before,old),(after,entry),(live,entry)):
        require(typed([r for r in doc[regs] if r.get('path')==PATH or r.get('id')==RID],[e]), 'sota64_dossier_unique_current_registration')
    require(typed([e for e in before[regs] if e.get('path')!=PATH],[e for e in after[regs] if e.get('path')!=PATH])
            and NOTE not in before and typed({k:v for k,v in before.items() if k!=regs},{k:v for k,v in after.items() if k not in (regs,NOTE)}), 'sota64_dossier_unrelated_manifest_change')
    note=after[NOTE]
    require(all(typed(note.get(k),v) for k,v in {'source':SOURCE,'source_pdf_sha256':PDF_SHA,'record':RID,
        'original_printed':[32,33],'physical_pdf':[33,34],'exact_verified_input_manifest_blob':blob(before_raw),
        'actual_source_verification':'source_pdf_hash_verified','prior_semantic_commit':PC,'prior_semantic_blob':PB,
        'semantic_commit':SC,'semantic_blob':SB,'candidate_sha256':c['candidate_sha256'],'immutable_sha256':c['immutable_sha256'],
        'prewrite_archive_sha256':PRE,'confirmation':'verified','corrected_fields':[FIELD],
        'newly_confirmed_mechanical_fields':1,'new_global_contiguous_pages':0}.items()), 'sota64_dossier_manifest_note')
    raw=artifact(transaction['historical_prewrite_zip_artifact'])
    require(digest(raw)==PRE, 'sota64_dossier_original_prewrite_archive')
    journal={k:artifact(transaction['prewrite_journal_artifact'][k]) for k in ('baseline','candidate','plan')}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        expected_members={'prior.yml','review.md','stage.json','journal/baseline.yml','journal/candidate.yml','journal/plan.json',MANIFEST}
        require(len(z.namelist())==len(expected_members) and set(z.namelist())==expected_members
                and sum(i.file_size for i in z.infolist())<=8*1024*1024 and z.testzip() is None, 'sota64_dossier_archive_members')
        require(all(z.read('journal/'+f)==journal[k] for k,f in [('baseline','baseline.yml'),('candidate','candidate.yml'),('plan','plan.json')])
                and z.read(MANIFEST)==before_raw and bool(z.read('review.md').strip())
                and digest(journal['baseline'])==note['baseline_sha256'], 'sota64_dossier_original_inputs')
        prior=z.read('prior.yml')
    plan=json.loads(journal['plan'],object_pairs_hook=pairs)
    require(plan.get('status')=='preflighted' and typed({**plan,'status':'verified','commit_sha':SC,'readback_blob_sha':SB},c), 'sota64_dossier_plan_confirm')
    require(blob(prior)==PB and prior==git.read(PATH,PC), 'sota64_dossier_predecessor_bytes')
    git.ancestor(PC,SC)
    candidate=journal['candidate']
    require(blob(candidate)==SB and candidate==git.read(PATH,SC)==git.read(PATH) and digest(candidate)==c['candidate_sha256'], 'sota64_dossier_candidate_bytes')
    previous,current=parse(prior),parse(candidate)
    old_value,new_value=ptr(previous,FIELD),ptr(current,FIELD)
    require(type(old_value) is str and type(new_value) is str and old_value!=new_value, 'sota64_dossier_changed_field')
    adjusted=copy.deepcopy(previous); node=adjusted
    for key in FIELD.strip('/').split('/')[:-1]: node=node[key]
    node[FIELD.split('/')[-1]]=new_value
    require(typed(adjusted,current), 'sota64_dossier_unrelated_semantic_change')
    return {'status':'consistent_original_index_artifacts','schema':'sota64-dossier-replacement-readback/v1',
            'index_commit':IC,'index_blob':IB,'receipt_sha256':READBACK,'snapshot_sha256':SNAPSHOT,
            'historical_index_parent_blob':blob(before_raw),'receipt_prior_blob_checked':False,
            'predecessor_semantic_commit':PC,'predecessor_semantic_blob':PB,'predecessor_original_receipt_verified':False,
            'separate_raw_connector_manifest_capture_archived':False,'independent_custody_attested_by_adapter':False,'formal_acceptance':False}
