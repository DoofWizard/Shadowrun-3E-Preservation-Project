"""Read-only validation of retained SOTA2064 replacement index receipts.

A verified replacement does not attest the predecessor's original journal or
independent custody. Original inventory and editorial acceptance stay separate.
"""
import copy
import io
import json
import zipfile
from inline_index_receipt import artifact, blob, digest, pairs, require
from sota64_index_receipts import MANIFEST, SOURCE, PDF_SHA, pin, folios
from r3r_recent_index_receipts import typed

ORZET = 'rules/language/sota64-orzet-learning-pronunciation-p167-168.yml'
PRISON = 'references/sota64/running-in-the-joint-p97.yml'
MOTION = 'rules/magic/sota64-adept-powers-p64-68.yml'
SNITCH = 'rules/matrix/sota64-snitch-psychotropic-black-ic-p98.yml'
DECEMBER_SCOPES = {MOTION: ([67, 67], [68, 68]), SNITCH: ([98, 98], [99, 99])}
SCOPES = {
    ORZET: ('rule.language.sota64-orzet-learning-pronunciation-p167-168', [167, 168], [168, 169],
            'rule_exact', 'orzet_training_purpose_reconciliation_2026_11_30', '', 'prior.yml',
            'prior_semantic_commit', 'prior_semantic_blob', '/data/learning/optional_training_test_purpose'),
    PRISON: ('guidance.sota64-running-in-the-joint-p97', [97, 97], [98, 98],
             'campaign_guidance', 'prison_magic_guidance_correction_2026_11_30', 'prison-journal/', 'prison-prior.yml',
             'previous_semantic_commit', 'previous_semantic_blob', '/data/magic'),
    MOTION: ('rule.magic.sota64-adept-powers-p64-68', [64, 68], [65, 69], 'rule_exact',
             'motion_sense_background_count_reconciliation_2026_12_01', 'motion-journal/',
             'motion-journal/prior-live.yml', 'prior_semantic_commit', 'prior_semantic_blob', '/data/powers/motion_sense/test'),
    SNITCH: ('rule.matrix.sota64-snitch-psychotropic-black-ic-p98', [98, 98], [99, 99], 'rule_exact',
             'snitch_secret_test_actor_reconciliation_2026_12_01', 'snitch-secrecy-journal/',
             'snitch-secrecy-journal/prior-live.yml', 'prior_semantic_commit', 'prior_semantic_blob', '/data/game_test/secrecy'),
}
ORZET_KEYS = {'commit', 'blob', 'bytes', 'sha256', 'readback', 'semantic_commit', 'semantic_blob'}
PRISON_KEYS = {'semantic_commit', 'semantic_blob', 'semantic_readback', 'index_commit', 'index_blob',
               'index_readback', 'prewrite_archive_sha256', 'new_mechanical_fields',
               'corrected_campaign_guidance_fields', 'indexed_records', 'global_page_credit', 'independent_book_acceptance'}

DECEMBER_KEYS = {'semantic_commit','semantic_blob','semantic_bytes','semantic_commit_and_main_exact_blob_recomputed',
                 'index_commit','index_blob','index_bytes','index_commit_and_main_exact_blob_recomputed',
                 'unrelated_registrations_preserved','prewrite_archive_sha256','global_page_credit'}


def verify(git, receipt, receipt_raw, snapshot, transaction, transition, parse, ptr):
    """Bind original bytes, actual replacement transition and prior record identity."""
    confirm = transaction.get('confirm', {})
    path = confirm.get('path')
    require(path in SCOPES, 'sota64_correction_path')
    rid, printed, pdf, cls, note_key, prefix, prior_name, pc, pb, field = SCOPES[path]
    require(typed(json.loads(receipt_raw, object_pairs_hook=pairs), receipt), 'sota64_correction_receipt_bytes')
    require(all(confirm.get(k) == v for k, v in {'protocol':'sr3-gate/v1', 'status':'verified',
            'source':SOURCE, 'pdf_sha256':PDF_SHA, 'record_id':rid,
            'printed_pages':folios(printed), 'pdf_pages':folios(pdf)}.items()), 'sota64_correction_confirm_scope')
    sc, sb = confirm.get('commit_sha'), confirm.get('readback_blob_sha')
    require(pin(sc) and pin(sb) and confirm.get('expected_blob_sha') == sb and
            pin(confirm.get('candidate_sha256'), 64) and pin(confirm.get('immutable_sha256'), 64),
            'sota64_correction_semantic_pins')
    require((receipt.get('semantic_commit'), receipt.get('semantic_blob')) == (sc, sb), 'sota64_correction_semantic_identity')
    if path == ORZET:
        require(set(receipt) == ORZET_KEYS and receipt['readback'] ==
                'live connector blob and local exact index match; separate raw full connector readback not archived',
                'sota64_orzet_receipt_shape_or_claim')
        require(type(receipt['bytes']) is int and receipt['bytes'] == len(snapshot) and
                receipt['sha256'] == digest(snapshot), 'sota64_orzet_snapshot_digest')
        index, ib = receipt['commit'], receipt['blob']
    elif path in DECEMBER_SCOPES:
        require(set(receipt) == DECEMBER_KEYS and
                receipt['semantic_commit_and_main_exact_blob_recomputed'] is True and
                receipt['index_commit_and_main_exact_blob_recomputed'] is True, 'sota64_december_receipt_shape_or_claim')
        require(type(receipt['index_bytes']) is int and receipt['index_bytes'] == len(snapshot) and
                type(receipt['semantic_bytes']) is int and receipt['semantic_bytes'] == len(git.read(path,sc)) and
                typed(receipt['global_page_credit'],0), 'sota64_december_receipt_sizes_or_credit')
        index, ib = receipt['index_commit'], receipt['index_blob']
    else:
        require(set(receipt) == PRISON_KEYS and receipt['semantic_readback'] ==
                'matching live and pinned commit blob and connector text; expected staged blob matches' and
                receipt['index_readback'] == 'matching pinned and current manifest blob and connector text; matches local generated index bytes',
                'sota64_prison_receipt_shape_or_claim')
        require(all(type(receipt[k]) is int and receipt[k] == v for k,v in {
                'new_mechanical_fields':0,'corrected_campaign_guidance_fields':1,'indexed_records':1,'global_page_credit':0}.items())
                and receipt['independent_book_acceptance'] is False, 'sota64_prison_counts_or_acceptance')
        index, ib = receipt['index_commit'], receipt['index_blob']
    require(pin(index) and pin(ib) and blob(snapshot) == ib and snapshot == git.read(MANIFEST,index) and
            transition.get('status') == 'new_or_changed_verified_registration' and
            transition.get('index_commit') == transaction.get('index_commit') == index and
            type(transition.get('prior_same_record_registrations')) is int and
            transition['prior_same_record_registrations'] == 1, 'sota64_correction_actual_transition')
    parent = transition['index_parent']; pointer = transition['index_pointer']
    require(pin(parent) and (path not in (ORZET, MOTION, SNITCH) or parent == sc), 'sota64_correction_index_parent')
    parent_raw = git.read(MANIFEST,parent); before, after = parse(parent_raw), parse(snapshot)
    identity = {'id':SOURCE,'source_pdf_sha256':PDF_SHA,'catalog_number':'FanPro25004',
                'publisher':'FanPro','edition':'SR3','physical_pdf_pages':170}
    require(all(all(typed(doc.get(k),v) for k,v in identity.items()) for doc in (before,after)), 'sota64_correction_manifest_identity')
    old, new = ptr(before,pointer), ptr(after,pointer)
    expected = {'id':rid,'path':path,'range_printed':printed,'range_pdf':pdf,'content_class':cls,
                'commit':sc,'blob':sb,'gate':'verified','contiguous_advance':False}
    require(typed(new,expected) and isinstance(old,dict) and pin(old.get('commit')) and pin(old.get('blob')) and
            old['commit'] != sc and old['blob'] != sb and typed(old,{**expected,'commit':old['commit'],'blob':old['blob']}),
            'sota64_correction_registration')
    regs = 'verified_semantic_records'
    require(all(sum(isinstance(e,dict) and (e.get('path')==path or e.get('id')==rid) for e in doc[regs])==1 for doc in (before,after)),
            'sota64_correction_duplicate_registration')
    require(typed([e for e in before[regs] if e.get('path')!=path],[e for e in after[regs] if e.get('path')!=path]) and
            note_key not in before and typed({k:v for k,v in before.items() if k!=regs},{k:v for k,v in after.items() if k not in (regs,note_key)}),
            'sota64_correction_unrelated_change')
    note = after[note_key]
    correction_printed, correction_pdf = DECEMBER_SCOPES.get(path, (printed,pdf))
    require(all(typed(note.get(k),v) for k,v in {'source_pdf_sha256':PDF_SHA,'exact_verified_input_manifest_blob':blob(parent_raw),
            'record':rid,'original_printed':correction_printed,'physical_pdf':correction_pdf,pc:old['commit'],pb:old['blob'],
            'semantic_commit':sc,'semantic_blob':sb,'candidate_sha256':confirm['candidate_sha256'],
            'immutable_sha256':confirm['immutable_sha256'],'confirmation':'verified','corrected_fields':[field],
            'new_global_contiguous_pages':0}.items()), 'sota64_correction_manifest_note')
    expected_zip = note.get('prewrite_archive_sha256') if path==ORZET else receipt['prewrite_archive_sha256']
    if path in DECEMBER_SCOPES:
        require(typed(receipt['unrelated_registrations_preserved'],len(before[regs])-1) and
                typed(note.get('prewrite_archive_sha256'),expected_zip) and
                typed(note.get('source'),SOURCE) and typed(note.get('actual_source_verification'),'source_pdf_hash_verified') and
                typed(note.get('newly_confirmed_mechanical_fields'),1), 'sota64_december_note_or_count')
    raw = artifact(transaction['historical_prewrite_zip_artifact'])
    require(pin(expected_zip,64) and digest(raw)==expected_zip, 'sota64_correction_prewrite_zip_digest')
    j = transaction['prewrite_journal_artifact']; journal = {k:artifact(j[k]) for k in ('baseline','candidate','plan')}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist();require(len(names)==len(set(names)) and len(names)<=32 and
                sum(i.file_size for i in z.infolist())<=8*1024*1024 and z.testzip() is None,
                'sota64_correction_prewrite_zip_integrity')
        require(all(z.read(prefix+f)==journal[k] for k,f in [('baseline','baseline.yml'),('candidate','candidate.yml'),('plan','plan.json')]),
                'sota64_correction_prewrite_zip_members')
        prior=z.read(prior_name)
        if path in DECEMBER_SCOPES:
            require(z.read(prefix+'input-manifest.yml') == parent_raw and
                    bool(z.read(prefix+'source-review.txt').strip()) and
                    digest(journal['baseline']) == note.get('baseline_sha256'), 'sota64_december_original_inputs')
    require(blob(prior)==old['blob'] and prior==git.read(path,old['commit']), 'sota64_correction_predecessor_bytes')
    git.ancestor(old['commit'],sc)
    plan=json.loads(journal['plan'],object_pairs_hook=pairs)
    require(plan.get('status')=='preflighted' and typed({**plan,'status':'verified','commit_sha':sc,'readback_blob_sha':sb},confirm),
            'sota64_correction_plan_confirm')
    require(journal['candidate']==git.read(path,sc)==git.read(path) and blob(journal['candidate'])==sb and
            digest(journal['candidate'])==confirm['candidate_sha256'], 'sota64_correction_candidate_bytes')
    if path in DECEMBER_SCOPES:
        # A narrow one-field replacement, not permission to change adjacent rules.
        prior_doc, candidate_doc = parse(prior), parse(journal['candidate'])
        old_value, new_value = ptr(prior_doc,field), ptr(candidate_doc,field)
        require(not typed(old_value,new_value) and type(old_value) is str and type(new_value) is str,
                'sota64_december_field_not_changed')
        adjusted = copy.deepcopy(prior_doc)
        node = adjusted
        segments = field.strip('/').split('/')
        for segment in segments[:-1]: node = node[segment]
        node[segments[-1]] = new_value
        require(typed(adjusted,candidate_doc), 'sota64_december_unrelated_record_change')
    schema = ('sota64-december-one-field-replacement/v1' if path in DECEMBER_SCOPES else
              'sota64-orzet-replacement-receipt/v1' if path==ORZET else 'sota64-prison-guidance-replacement-receipt/v1')
    return {'status':'consistent_original_index_artifacts','schema':schema,
            'index_commit':index,'index_blob':ib,'receipt_sha256':digest(receipt_raw),'snapshot_sha256':digest(snapshot),
            'receipt_prior_blob':None,'receipt_prior_blob_checked':False,'historical_index_parent_blob':blob(parent_raw),
            'predecessor_semantic_commit':old['commit'],'predecessor_semantic_blob':old['blob'],
            'predecessor_original_receipt_verified':False,'separate_raw_connector_manifest_capture_archived':False,
            'independent_custody_attested_by_adapter':False,'formal_acceptance':False}
