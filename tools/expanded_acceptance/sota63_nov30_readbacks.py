"""Read-only, exact historical SOTA63 replacement receipts, November 28-30, 2026.

The retained readback summaries and frozen index snapshots are not independent
historical editorial/custody attestations or whole-book acceptance.
"""
import copy
import json
from inline_index_receipt import artifact, blob, digest, pairs, require
from index_transition import verify as verify_transition, _identity, _gate, _registrations

MANIFEST = 'sources/manifests/StateOfTheArt2063.yml'
SOURCE = 'source.fanpro-10664'
PDF_SHA = 'a49f6c0030ed18e8541a7d45ca2a263ada608e6a22689287a4d234caa471265a'
SAMPLES = 'rules/genetech/general-and-compatibility.yml'
REVERSE = 'procedures/magic/ritual-sorcery-reverse-link.yml'
BINDER = 'rules/genetech/immunization-and-protective-agents.yml'
BINDER_ZIP_SHA = 'c168affb96204be35c20790a2648dd629fefa2221f2996de7f1ef35ddb589892'
# Exact historical identities, independently reconciled with original archive bytes.
# page, class, row, semantic, blob, index, index blob, old semantic, old blob,
# archived receipt SHA256, archived snapshot SHA256, parent manifest blob
SCOPES = {
    BINDER: ((29,30), 'rule_exact', 108,
        'e9836a11c10be5b8d92ae9d133452c811ccd7aac', 'd93ffec7495ff0495399c694161a767ccccc9bd7',
        '6f49b0a2e6b2361adf469c8dbcb57cfff5e849c2', '13fe99e8c0ec2a2847eff9d7a21dd4bcfc795469',
        'eccd5f55cc625ccfa9db242a2063cb431ffdeeac', 'ca86fbb2bb3dfce1039bf49e50d17533d9de902c',
        '29019d695ebe3a00fa499a43f3d571a95aa1d43e4af3501342d98b3d74a67459',
        '246cddb3d1e31366d1aa3168f2664d26378983346b59736ae6d396729483968c',
        '3b18d6a0cbe6062724f9c8aaae3056aaf283a0d7'),
    SAMPLES: (25, 'rule_exact', 113,
        '07a097ac68ba1d67e030919030ac6ffcb06ffc52', 'c32b41bc83132ad93683f01c4c59e72b2a5d47c8',
        'cd9bc2e4850d5c4ef40eef4f888e6e5d3a342b5d', '877af7db698750fd073e549ec2996764c602fb52',
        'd2de3f061f922a03ca13c8415756e20ab0845338', 'ee7d8b067bc7f1fd26e96a20629dfe5778436462',
        'ddd3050a5055e35facbd5ef362bf7be4f5e9e2b27d8e8daf7c4ef2fbfd7ba299',
        'f1c0d48f32a9869a00e8b93a0dcf08f0fbfb77595c0892a804b576d6771857e2',
        '13fe99e8c0ec2a2847eff9d7a21dd4bcfc795469'),
    REVERSE: (49, 'rule_procedure', 121,
        '297bb5fe66fa78fa273425d21d959a73d43717c4', '997f9678089321191ecb39376149691b864bd3da',
        '8a88f536fc8324e7a53663b1f432bdc47299db95', '064d368552e04348af5ed82813103321806b4529',
        '13ead257bc5f7314366310b4c495043f9bda655c', '35d0c248015da6605ee93aadce021d2b76c266b4',
        '92b9bb6de81c502e86bc3e3dba052196cf04848dc610b0a613410adf5c376c42',
        '1dc3c1be0a2591d57e576bdce2f608f10709f35e61ee8b9e5e7e197ffc8dd85b',
        '877af7db698750fd073e549ec2996764c602fb52'),
}


# The earlier rounding revision shares BINDER's record path. It must be selected
# by exact historical commit, never by the current record's path alone.
ROUNDING_SCOPE = ((29,30), 'rule_exact', 107,
    'eccd5f55cc625ccfa9db242a2063cb431ffdeeac', 'ca86fbb2bb3dfce1039bf49e50d17533d9de902c',
    '1b0f10a721773ed54a2562f4f8158daae6879def', 'b7bbff3d1b8266b1730b0010b99046e6f6b51321',
    '0358fda612d3a94faff4198504cefe74f36ae803', 'a3e92e53661c72fd98ac6a4c9ce9cf3ae5743cee',
    '437819df52b69c718df809029b9c71c74d32692e7396dcfce2a47b75608c83d0',
    '053fbe623b532095c5433b0b38237ea4e1ff0ed2c12f64e5f28e6f3b41f61021',
    '42b16b9a0873cec99d1102978b610726377ed900')
ROUNDING_SEMANTIC_READBACK_SHA = '8f92be13e293f2e50da9719e92f138ea17aba56c556b20b60524dbfe4461a6c5'


def is_rounding(receipt, confirm):
    return confirm.get('path') == BINDER and (confirm.get('commit_sha') == ROUNDING_SCOPE[3] or
        receipt.get('registered_semantic_commit') == ROUNDING_SCOPE[3])


def same(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def applies(manifest, receipt, confirm):
    if manifest != MANIFEST or not isinstance(confirm, dict) or not isinstance(receipt, dict):
        return False
    if is_rounding(receipt,confirm):
        return True
    scope = SCOPES.get(confirm.get('path'))
    if confirm.get('path') == BINDER:
        return confirm.get('commit_sha') == scope[3] or receipt.get('semantic_commit') == scope[3]
    return scope is not None and (confirm.get('commit_sha') == scope[3] or
        'exact_commit_and_live_readback_equals_deterministic_utf8_candidate' in receipt or
        'semantic_exact_commit_and_live_readback' in receipt)


def verify(git, receipt, raw, snapshot, transaction, transition, parse, ptr):
    c = transaction.get('confirm', {})
    require(applies(MANIFEST, receipt, c), 'sota63_nov30_scope')
    path = c['path']
    rounding = is_rounding(receipt,c)
    page, cls, row, sem, sb, idx, ib, old, ob, rh, sh, pb = ROUNDING_SCOPE if rounding else SCOPES[path]
    rid = {SAMPLES:'rule.genetech.general-and-compatibility', REVERSE:'procedure.magic.ritual-sorcery-reverse-link',
           BINDER:'rule.genetech.immunization-and-protective-agents'}[path]
    lo, hi = page if isinstance(page, tuple) else (page,page)
    printed, pdf = [lo,hi], [lo+1,hi+1]
    folio = lambda span: str(span[0]) if span[0] == span[1] else f'{span[0]}-{span[1]}'
    iparent = ('5ed0afee064ceed319bd0dfd4084305cdcafcfae' if rounding else
        '17381d6cb69994d830c900c29deb8f6c08ce2aba' if path == BINDER else sem)
    pointer = f'/postscan_verified_mechanics_recovery/verified_semantic_records/{row}'
    require(digest(raw) == rh and same(json.loads(raw, object_pairs_hook=pairs), receipt), 'sota63_nov30_original_receipt_pin')
    require(digest(snapshot) == sh and blob(snapshot) == ib, 'sota63_nov30_original_snapshot_pin')
    expected = {'protocol':'sr3-gate/v1','status':'verified','source':SOURCE,'pdf_sha256':PDF_SHA,
        'path':path,'record_id':rid,'printed_pages':folio(printed),'pdf_pages':folio(pdf),
        'commit_sha':sem,'expected_blob_sha':sb,'readback_blob_sha':sb}
    require(all(same(c.get(k),v) for k,v in expected.items()) and transaction.get('index_commit') == idx,
            'sota63_nov30_confirm_identity')
    actual = verify_transition(git, MANIFEST, idx, pointer, (rid,path,sem,sb), parse, ptr, blob)
    require(same(transition,actual) and actual['index_parent'] == iparent and actual['prior_same_record_registrations'] == 1,
            'sota63_nov30_transition')
    semantic = git.read(path,sem)
    require(blob(semantic) == sb and digest(semantic) == c.get('candidate_sha256') and
            git.read(path,iparent) == git.read(path,idx) == semantic and git.read(MANIFEST,idx) == snapshot,
            'sota63_nov30_actual_bytes')
    identity = {'semantic_commit':sem,'semantic_blob':sb,'index_commit':idx,'index_blob':ib}
    if rounding:
        identity = {'registered_semantic_commit':sem,'registered_semantic_blob':sb,'index_commit':idx,'manifest_blob':ib}
    elif path != BINDER:
        identity['index_bytes'] = len(snapshot)
    require(all(same(receipt.get(k),v) for k,v in identity.items()), 'sota63_nov30_readback_identity')
    if rounding:
        require(all(same(receipt.get(k),v) for k,v in {'status':'indexed','path':MANIFEST,
            'manifest_sha256':sh,'live_reported_blob':ib,'at_commit_reported_blob':ib,'local_expected_git_blob':ib,
            'exact_live_equals_commit':True,'unchanged_prefix_except_registered_row':True,
            'appended_evidence_exact':True,'byte_count':len(snapshot)}.items()), 'sota63_rounding_index_readback')
        require('historical_semantic_readback_artifact' in transaction, 'sota63_rounding_semantic_readback_required')
        sr_raw = artifact(transaction['historical_semantic_readback_artifact'])
        require(digest(sr_raw) == ROUNDING_SEMANTIC_READBACK_SHA, 'sota63_rounding_semantic_readback_pin')
        sr = json.loads(sr_raw, object_pairs_hook=pairs)
        require(same(sr,{'commit':sem,'commit_blob':sb,'live_blob':sb,'prior_blob':ob,
            'exact_candidate_equals_commit':True,'exact_candidate_equals_live':True}), 'sota63_rounding_semantic_readback')
    elif path == SAMPLES:
        require(all(same(receipt.get(k),v) for k,v in {
            'candidate_bytes':len(semantic),'candidate_sha256':digest(semantic),
            'exact_commit_and_live_readback_equals_deterministic_utf8_candidate':True,
            'raw_separate_connector_readback_not_archived':True,'index_sha256':sh,
            'index_exact_commit_and_live_readback_equals_submitted_utf8':True,
            'index_local_candidate_blob_matches_remote':True,'source_verify_after_index':'source_pdf_hash_verified'}.items()),
            'sota63_nov30_samples_readback')
    elif path == BINDER:
        require(all(same(receipt.get(k),v) for k,v in {'prewrite_archive_sha256':BINDER_ZIP_SHA,
            'new_mechanical_fields':1,'indexed_records':1,'global_page_credit':0,'independent_book_acceptance':False}.items()),
            'sota63_nov30_binder_readback')
        require('historical_prewrite_zip_artifact' in transaction and
            digest(artifact(transaction['historical_prewrite_zip_artifact'])) == BINDER_ZIP_SHA,
            'sota63_nov30_binder_prewrite_zip_pin')
    else:
        require(all(same(receipt.get(k),v) for k,v in {'semantic_readback_bytes':len(semantic),
            'semantic_exact_commit_and_live_readback':True,'index_exact_commit_and_live_readback':True,
            'fresh_visual_review':[39,40,50],'global_page_credit':0}.items()), 'sota63_nov30_reverse_readback')
    before_raw = git.read(MANIFEST,iparent)
    require(blob(before_raw) == pb, 'sota63_nov30_parent_manifest_pin')
    before, after = parse(before_raw),parse(snapshot)
    source = {'id':SOURCE,'source_pdf_sha256':PDF_SHA,'catalog_number':'FanPro10664','publisher':'FanPro','edition':'SR3'}
    require(all(all(same(doc.get(k),v) for k,v in source.items()) for doc in (before,after)), 'sota63_nov30_manifest_source')
    entry = {'id':rid,'path':path,'range_printed':printed,'range_pdf':pdf,
        'content_class':cls,'commit':sem,'blob':sb,'gate':'verified','contiguous_advance':False}
    previous = dict(entry,commit=old,blob=ob)
    require(same(ptr(before,pointer),previous) and same(ptr(after,pointer),entry), 'sota63_nov30_registration_scope')
    for doc, e in ((before,previous),(after,entry)):
        require(list(_registrations(doc,_identity(e))) == [(_identity(e),_gate(e))], 'sota63_nov30_duplicate_registration')
    reverted = copy.deepcopy(after)
    ptr(reverted,pointer).update(commit=old,blob=ob)
    if path in (SAMPLES,BINDER):
        # The original index commit also appends exactly one pinned source-local
        # reconciliation note. No other metadata or registration change is allowed.
        key, audit_pin = (('genetech_ritual_samples_validity_reconciliation_2026_11_30',
            'd46b429094d8a1ea06dc2cdab473b0467b2a83567eb45043296bb87b71a938e6') if path == SAMPLES else
            ('genetech_binder_applicability_correction_2026_11_30',
            '43216af5bbbab85c5b932b442a0a09c8e255b564f37ec3f959777c9ec3adcfdc'))
        if rounding:
            key, audit_pin = ('genetech_protective_rounding_correction_2026_11_28',
                '3da012b68605d43ea082fb0479216045bb1c76ca572076e7beb469c551a76733')
        require(key not in before and key in reverted, 'sota63_nov30_samples_audit_missing')
        audit = reverted.pop(key)
        require(digest(json.dumps(audit,sort_keys=True,allow_nan=False).encode()) ==
                audit_pin, 'sota63_nov30_audit_pin')
    require(same(reverted,before), 'sota63_nov30_unrelated_index_change')
    parent = git.run('rev-list','--parents','-n','1',sem).decode().split()
    require(len(parent)==2 and parent[0]==sem, 'sota63_nov30_semantic_parent')
    git.ancestor(old,parent[1]); prior=git.read(path,old)
    require(blob(prior)==ob and git.read(path,parent[1])==prior, 'sota63_nov30_predecessor_bytes')
    return {'status':'consistent_original_index_artifacts','schema':'sota63-nov28-rounding-readback/v1' if rounding else 'sota63-nov30-exact-readback/v1',
        'index_commit':idx,'index_blob':ib,'index_pointer':pointer,'receipt_sha256':rh,'snapshot_sha256':sh,
        'semantic_commit':sem,'semantic_blob':sb,'predecessor_commit':old,'predecessor_blob':ob,
        'actual_predecessor_bytes_checked':True,'receipt_prior_blob_checked':rounding,
        'predecessor_original_custody_verified':False,'independent_custody_attested_by_adapter':False,
        'formal_acceptance':False,'global_pages_advanced':0}
