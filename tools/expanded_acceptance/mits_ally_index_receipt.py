"""Exact original Dec 3 MitS ally index receipts, not successor acceptance."""
from validator import blob, sha, parse, ptr, encoded
from index_transition import verify as verify_transition, _registrations

MANIFEST = 'sources/manifests/MitS.yml'
SOURCE = 'source.mits'
SHA = 'd96829f0393ed61052d7d7b8ab9e355c37156788dd5594ff4bd1e30df6eed427'
# Original archived receipt and independently observed Git scope pins.
# (id, semantic, blob, index, index blob, parent manifest, prior record,
#  position, printed/pdf folios, ranges, additional printed/pdf, original prewrite digest)
SCOPES = {
    'rules/spirits/ally-services.yml': (
        'rule.spirits.ally-services', '00871b18419f4bae703284a1f703fc7fce588097',
        '6ae1157cbe09da4b0397c010059d194918615bcf', '493dc5a39c620d49ca8a75e0fd67e0f717433cb1',
        'a126d76165653260ee4dceb8bb8c64b791ae8bb3', '01615bc4b93e437d9d5f77f717b28717f2587686',
        '74b57d6fa1d91ebd16368f5bc0a99423739a15fe', 513, '109-110, 112', '110-111, 113',
        [109,110], [110,111], [112], [113], '28f3bbd163daa387a0c2b53af8e941053d67f638470f65b8ad32e0ef89db633f'),
    'rules/magic/mits-ally-release-banishing-original-p108-113.yml': (
        'rule.magic.mits-ally-release-banishing-original', '4916adee96570c2728992b1b76761fe2ecadb5c0',
        '53360f8f6f72ba73ecf7457b4b04220bb796712e', '8952549fd21c72f5afb3fec0a76be057146dab5d',
        '2c917bd43feb3b59947876e148b2ff404b4c2230', 'a126d76165653260ee4dceb8bb8c64b791ae8bb3',
        'f4e98f00b604d504026475a9214d9954f985afb4', 514, '108-109, 113', '109-110, 114',
        [108,109], [109,110], [113], [114], 'ea1a7b295665e376104a7acab7fcb81c441b1c62136f298c913cbdeb31e31e19'),
    'rules/spirits/losing-banishing-ally.yml': (
        'rule.spirits.losing-banishing-ally', '86a73424b0eff1572d279b47c6ce60b57f7d9f7f',
        '1fa4836969f8216cdbefcb7ea838ba78f4639662', '80e4e68149702753ad5430325dae25f4816f9c70',
        '2e35609583e3cdfd8ee97ff008ca53f161d96d1b', '2c917bd43feb3b59947876e148b2ff404b4c2230',
        'c66c3c507e36ba6d7c7d38d936d3cc2974a82d83', 515, '113', '114',
        [113,113], [114,114], [], [], 'd20c727b862a53544618422c458467601673692c13424504bc68400a468bb615'),
}
KEYS = {'date','kind','record_id','semantic_commit','semantic_blob','index_commit','index_manifest_blob',
        'prior_manifest_blob','index_candidate_sha256','registration_index_zero_based',
        'connector_readback_observed_at','readback_checks','transport','prewrite_archive_sha256',
        'mechanical_delta','formal_acceptance','global_page_credit','limitations'}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def exact(a,b):
    return encoded(a) == encoded(b)


def applies(manifest, receipt, confirm):
    return (manifest == MANIFEST and isinstance(receipt,dict) and
            receipt.get('kind') == 'live_verified_transaction' and isinstance(confirm,dict) and
            confirm.get('path') in SCOPES)


def envelope(receipt, snapshot, semantic_raw, scope):
    rid, sem, sb, idx, ib, parent, prior, n, printed, pdf, rp, rf, ap, af, pre = scope
    need(isinstance(receipt,dict) and set(receipt) == KEYS, 'mits_ally_receipt_fields')
    expected = {'kind':'live_verified_transaction','date':'2026-12-03','record_id':rid,
                'semantic_commit':sem,'semantic_blob':sb,'index_commit':idx,'index_manifest_blob':ib,
                'prior_manifest_blob':parent,'index_candidate_sha256':sha(snapshot),
                'registration_index_zero_based':n,'prewrite_archive_sha256':pre,
                'formal_acceptance':False,'global_page_credit':0}
    need(all(exact(receipt[k],v) for k,v in expected.items()), 'mits_ally_receipt_identity')
    need(blob(snapshot)==ib and blob(semantic_raw)==sb, 'mits_ally_original_blob')
    expected_checks = {k:{'connector_sha':pin,'independently_computed_git_blob':pin,
                         'bytes':len(raw),'byte_identical':True}
                       for k,pin,raw in (('semantic_commit_and_main',sb,semantic_raw),
                                         ('index_commit_and_main',ib,snapshot))}
    need(exact(receipt['readback_checks'],expected_checks), 'mits_ally_readback_checks')


def verify(git, receipt, snapshot, transaction, transition):
    c=transaction.get('confirm',{})
    path=c.get('path')
    need(path in SCOPES, 'mits_ally_index_scope')
    scope=SCOPES[path]
    rid,sem,sb,idx,ib,parent,prior,n,printed,pdf,rp,rf,ap,af,pre=scope
    pointer=f'/verified_source_specific_rule_sections/{n}'
    need(transaction.get('index_commit')==idx and transaction.get('index_pointer')==pointer and
         transaction.get('historical_index_pointer',pointer)==pointer, 'mits_ally_index_pointer')
    raw=git.read(path,sem)
    envelope(receipt,snapshot,raw,scope)
    need(snapshot==git.read(MANIFEST,idx) and raw==git.read(path), 'mits_ally_historical_live_bytes')
    expected={'protocol':'sr3-gate/v1','status':'verified','source':SOURCE,'pdf_sha256':SHA,
              'record_id':rid,'path':path,'printed_pages':printed,'pdf_pages':pdf,
              'commit_sha':sem,'readback_blob_sha':sb,'expected_blob_sha':sb,'candidate_sha256':sha(raw)}
    need(all(k in c and exact(c[k],v) for k,v in expected.items()), 'mits_ally_confirm_identity')
    rec=parse(raw)
    need(all(k in rec and exact(rec[k],v) for k,v in {'id':rid,'source':SOURCE,'edition_scope':'SR3',
          'content_class':['rule_exact'],'printed_pages':printed,'pdf_pages':pdf}.items()), 'mits_ally_record_identity')
    identity=(rid,path,sem,sb)
    t=verify_transition(git,MANIFEST,idx,pointer,identity,parse,ptr,blob)
    need(exact(t,transition) and t['index_parent']==sem,'mits_ally_transition')
    old=git.read(MANIFEST,t['index_parent'])
    need(blob(old)==parent,'mits_ally_parent_manifest')
    prev=git.run('rev-parse',sem+'^').decode().strip()
    need(blob(git.read(path,prev))==prior,'mits_ally_predecessor_blob')
    before,after,live=map(parse,(old,snapshot,git.read(MANIFEST)))
    for m in (before,after,live):
        need(all(k in m and exact(m[k],v) for k,v in {'id':SOURCE,'source_pdf_sha256':SHA,
             'catalog_number':'FASA7907','edition':'SR3','publisher':'FASA Corporation'}.items()), 'mits_ally_manifest_identity')
    row=ptr(after,pointer)
    row_expected={'path':path,'record_id':rid,'range_printed':rp,'range_pdf':rf,'gate':'verified',
                  'commit':sem,'blob':sb,'candidate_sha256':sha(raw),'immutable_sha256':c['immutable_sha256'],
                  'source_sha256':SHA,'original_image_review':'complete_for_record','prior_blob':prior,'global_page_credit':0}
    if ap: row_expected['additional_printed_pages']=ap
    if af: row_expected['additional_pdf_pages']=af
    need(isinstance(row,dict) and set(row)==set(row_expected)|{'section'} and
         isinstance(row['section'],str) and row['section'].strip() and
         all(exact(row[k],v) for k,v in row_expected.items()), 'mits_ally_registration')
    need(exact(ptr(live,pointer),row) and list(_registrations(live,identity)).count((identity,'verified'))==1,
         'mits_ally_current_registration')
    need(len(after['verified_source_specific_rule_sections'])==n+1 and
         len(before['verified_source_specific_rule_sections'])==n,'mits_ally_append_position')
    after['verified_source_specific_rule_sections'].pop()
    need(exact(before,after),'mits_ally_not_single_append')
    return {'status':'consistent_original_index_artifacts','schema':'mits-ally-dec03-index-receipt/v1',
            'index_commit':idx,'index_blob':ib,'index_pointer':pointer,'prior_record_blob':prior,
            'independent_custody_attested_by_adapter':False,'predecessor_chain_accepted':False,
            'formal_acceptance':False,'global_pages_advanced':0}
