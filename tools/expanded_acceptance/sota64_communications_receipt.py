"""Read-only adapter for the retained FanPro25004 communications correction."""
import io
import json
import stat
import zipfile
from inline_index_receipt import artifact, blob, digest, pairs, require
from r3r_recent_index_receipts import typed
from sota64_index_receipts import MANIFEST, SOURCE, PDF_SHA, pin

PATH = 'equipment/sota64-communications-p36-37.yml'
ID = 'equipment.sota64-communications-p36-37'
NOTE = 'communications_duration_subject_2026_11_29'
FIELD = '/data/RF_tracker_game_test/minimum_duration_subject'


def verify(git, receipt, receipt_raw, snapshot, transaction, transition, parse, ptr):
    """Bind the actual original journal and one exact source-local replacement."""
    c = transaction['confirm']
    require(typed(json.loads(receipt_raw, object_pairs_hook=pairs), receipt) and
            set(receipt) == {'semantic_commit', 'semantic_blob', 'semantic_exact_readback',
                'index_commit', 'manifest_blob', 'index_bytes', 'historical_and_live_exact_readback'},
            'sota64_communications_receipt_shape')
    require(receipt['semantic_exact_readback'] is True and
            receipt['historical_and_live_exact_readback'] is True and
            type(receipt['index_bytes']) is int and receipt['index_bytes'] == len(snapshot),
            'sota64_communications_readback')
    require(all(typed(c.get(k), v) for k, v in {'protocol':'sr3-gate/v1', 'status':'verified',
            'path':PATH, 'record_id':ID, 'source':SOURCE, 'pdf_sha256':PDF_SHA,
            'printed_pages':'36-37', 'pdf_pages':'37-38'}.items()),
            'sota64_communications_confirm_scope')
    sc, sb, ix, ib = (receipt[k] for k in ('semantic_commit','semantic_blob','index_commit','manifest_blob'))
    require(all(pin(x) for x in (sc,sb,ix,ib)) and
            (c.get('commit_sha'),c.get('expected_blob_sha'),c.get('readback_blob_sha')) == (sc,sb,sb) and
            all(pin(c.get(k),64) for k in ('candidate_sha256','immutable_sha256')),
            'sota64_communications_semantic_pins')
    require(snapshot == git.read(MANIFEST,ix) and blob(snapshot)==ib and
            transition.get('status')=='new_or_changed_verified_registration' and
            transition.get('index_commit')==transaction.get('index_commit')==ix and
            transition.get('index_parent')==sc and typed(transition.get('prior_same_record_registrations'),1),
            'sota64_communications_actual_transition')
    parent_raw=git.read(MANIFEST,sc); before,after=parse(parent_raw),parse(snapshot)
    identity={'id':SOURCE,'source_pdf_sha256':PDF_SHA,'catalog_number':'FanPro25004',
              'publisher':'FanPro','edition':'SR3','physical_pdf_pages':170}
    require(all(all(typed(doc.get(k),v) for k,v in identity.items()) for doc in (before,after)),
            'sota64_communications_manifest_identity')
    pointer=transition['index_pointer']; old,new=ptr(before,pointer),ptr(after,pointer)
    expected={'id':ID,'path':PATH,'range_printed':[36,37],'range_pdf':[37,38],
              'content_class':'equipment_stat','commit':sc,'blob':sb,'gate':'verified','contiguous_advance':False}
    require(isinstance(old,dict) and pin(old.get('commit')) and pin(old.get('blob')) and
            old['commit']!=sc and old['blob']!=sb and typed(new,expected) and
            typed(old,{**expected,'commit':old['commit'],'blob':old['blob']}),
            'sota64_communications_registration')
    regs='verified_semantic_records'
    require(all(sum(isinstance(e,dict) and (e.get('path')==PATH or e.get('id')==ID) for e in doc[regs])==1
                for doc in (before,after)) and
            typed([e for e in before[regs] if e.get('path')!=PATH],[e for e in after[regs] if e.get('path')!=PATH]),
            'sota64_communications_registration_inventory')
    require(NOTE not in before and typed({k:v for k,v in before.items() if k!=regs},
            {k:v for k,v in after.items() if k not in (regs,NOTE)}),
            'sota64_communications_unrelated_change')
    note=after[NOTE]
    require(all(typed(note.get(k),v) for k,v in {'source':SOURCE,'source_pdf_sha256':PDF_SHA,
            'exact_verified_input_manifest_blob':blob(parent_raw),'actual_verify_source':'source_pdf_hash_verified',
            'printed':[36,37],'pdf':[37,38],'record':ID,'prior_commit':old['commit'],'prior_blob':old['blob'],
            'semantic_commit':sc,'semantic_blob':sb,'candidate_sha256':c['candidate_sha256'],
            'immutable_sha256':c['immutable_sha256'],'confirmation':'verified','corrected_fields':[FIELD],
            'newly_confirmed_mechanical_fields':1,'new_global_contiguous_pages':0}.items()),
            'sota64_communications_manifest_note')
    raw=artifact(transaction['historical_prewrite_zip_artifact'])
    require(pin(note.get('prewrite_archive_sha256'),64) and digest(raw)==note['prewrite_archive_sha256'],
            'sota64_communications_prewrite_zip_digest')
    j={k:artifact(transaction['prewrite_journal_artifact'][k]) for k in ('baseline','candidate','plan')}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and set(names)=={'prior-manifest.yml','prior-record.yml',
                'baseline.yml','candidate.yml','plan.json','review.json'} and
                all(stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG) for i in z.infolist()) and
                sum(i.file_size for i in z.infolist())<=8*1024*1024 and z.testzip() is None,
                'sota64_communications_prewrite_zip_integrity')
        require(all(z.read(f)==j[k] for k,f in [('baseline','baseline.yml'),('candidate','candidate.yml'),('plan','plan.json')]) and
                z.read('prior-manifest.yml')==parent_raw,'sota64_communications_prewrite_zip_members')
        prior=z.read('prior-record.yml')
    require(blob(prior)==old['blob'] and prior==git.read(PATH,old['commit']),
            'sota64_communications_predecessor_bytes')
    git.ancestor(old['commit'],sc)
    plan=json.loads(j['plan'],object_pairs_hook=pairs)
    require(plan.get('status')=='preflighted' and typed({**plan,'status':'verified','commit_sha':sc,'readback_blob_sha':sb},c),
            'sota64_communications_plan_confirm')
    require(j['candidate']==git.read(PATH,sc)==git.read(PATH) and blob(j['candidate'])==sb and
            digest(j['candidate'])==c['candidate_sha256'],'sota64_communications_candidate_bytes')
    return {'status':'consistent_original_index_artifacts','schema':'sota64-communications-replacement-receipt/v1',
            'index_commit':ix,'index_blob':ib,'receipt_sha256':digest(receipt_raw),'snapshot_sha256':digest(snapshot),
            'receipt_prior_blob':None,'receipt_prior_blob_checked':False,'historical_index_parent_blob':blob(parent_raw),
            'predecessor_semantic_commit':old['commit'],'predecessor_semantic_blob':old['blob'],
            'predecessor_original_receipt_verified':False,'independent_custody_attested_by_adapter':False,
            'formal_acceptance':False}
