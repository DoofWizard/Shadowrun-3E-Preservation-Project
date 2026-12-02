"""Read-only verification of two original FASA7907 p24 index receipts.

Not a successor-chain verifier, independent custody attestation, or source
acceptance. Discontiguous record folios must remain discontiguous.
"""
import json
from validator import blob, sha, parse, ptr, encoded
from index_transition import verify as verify_transition, _registrations

MANIFEST = 'sources/manifests/MitS.yml'
SOURCE = 'source.mits'
SHA = 'd96829f0393ed61052d7d7b8ab9e355c37156788dd5594ff4bd1e30df6eed427'
SCOPES = {
    'options/magic/path-adept-magician.yml': (
        'option.magic.path-adept-magician', 'character_option',
        'acf34200bd264dcbd5b318ba89c549375132a9a9', 'a47086866228e1a5de644b11482502006fc63675',
        '89969a5eb38997b15ae2d26e39cfa79c3a228ec1', '4d731a506cac008874aac7289454a81ec964ebd4',
        '462d82527690009ee034aedbafdc74bca0d36ccd', '0415ab1def3f488b9f27dbae9e68a577b76c90e2', 417),
    'rules/magic/mits-magicians-way-original-p22.yml': (
        'rule.magic.mits-magicians-way-original', 'rule_exact',
        'd1480bb89a00301493c1577645f5af193d71498c', 'a69409a8aca9d1865dbc7c9cd62b0fab47e11860',
        '0cf2600d58ac80563029defaaf9b6b689ac109f1', '1dbe2e390cab679434d3195088cd17b22c0900af',
        '74d1a617389c3a67f6558ff4b6e47139c52f01a6', '4d731a506cac008874aac7289454a81ec964ebd4', 418),
}
KEYS = {'commit', 'prior_blob', 'readback_blob', 'readback_size', 'exact_git_blob_and_size_equal'}


def need(ok, code):
    if not ok:
        raise ValueError(code)


def exact(a, b):
    return encoded(a) == encoded(b)


def applies(manifest, receipt, confirm):
    return (manifest == MANIFEST and isinstance(receipt, dict) and
            'exact_git_blob_and_size_equal' in receipt and isinstance(confirm, dict) and
            confirm.get('path') in SCOPES)


def verify(git, receipt, snapshot, transaction, transition):
    c = transaction.get('confirm', {})
    path = c.get('path')
    need(path in SCOPES, 'mits_magician_index_scope')
    rid, cls, semantic, sb, index, ib, prior, parent_blob, n = SCOPES[path]
    pointer = f'/verified_source_specific_rule_sections/{n}'
    need(transaction.get('index_commit') == index and
         transaction.get('index_pointer') == pointer and
         transaction.get('historical_index_pointer', pointer) == pointer,
         'mits_magician_index_pointer')
    need(isinstance(receipt, dict) and set(receipt) == KEYS and
         exact(receipt, {'commit': index, 'prior_blob': parent_blob, 'readback_blob': ib,
                         'readback_size': len(snapshot), 'exact_git_blob_and_size_equal': True}),
         'mits_magician_index_receipt')
    need(blob(snapshot) == ib and snapshot == git.read(MANIFEST, index),
         'mits_magician_original_snapshot')
    raw = git.read(path, semantic)
    need(blob(raw) == sb and raw == git.read(path), 'mits_magician_semantic_bytes')
    expected = {'protocol':'sr3-gate/v1','status':'verified','source':SOURCE,'pdf_sha256':SHA,
                'record_id':rid,'path':path,'printed_pages':'22,24','pdf_pages':'23,25',
                'commit_sha':semantic,'readback_blob_sha':sb,'expected_blob_sha':sb,
                'candidate_sha256':sha(raw)}
    need(all(k in c and exact(c[k],v) for k,v in expected.items()), 'mits_magician_confirm_identity')
    r = parse(raw)
    need(all(k in r and exact(r[k],v) for k,v in {'id':rid,'source':SOURCE,'edition_scope':'SR3',
         'content_class':[cls],'printed_pages':'22,24','pdf_pages':'23,25'}.items()), 'mits_magician_record_identity')
    identity = (rid,path,semantic,sb)
    t = verify_transition(git,MANIFEST,index,pointer,identity,parse,ptr,blob)
    need(exact(t,transition) and t['index_parent'] == semantic, 'mits_magician_transition')
    old = git.read(MANIFEST, t['index_parent'])
    need(blob(old) == parent_blob, 'mits_magician_parent_manifest')
    prev = git.run('rev-parse',semantic+'^').decode().strip()
    need(blob(git.read(path,prev)) == prior, 'mits_magician_predecessor_blob')
    before, after, live = map(parse,(old,snapshot,git.read(MANIFEST)))
    for m in (before,after,live):
        need(all(k in m and exact(m[k],v) for k,v in {'id':SOURCE,'source_pdf_sha256':SHA,
             'catalog_number':'FASA7907','edition':'SR3','publisher':'FASA Corporation'}.items()),
             'mits_magician_manifest_identity')
    row = ptr(after,pointer)
    expected_row = {'path':path,'record_id':rid,'range_printed':[22,24],'range_pdf':[23,25],
                    'gate':'verified','commit':semantic,'blob':sb,'candidate_sha256':sha(raw),
                    'immutable_sha256':c['immutable_sha256'],'source_sha256':SHA,
                    'original_image_review':'complete_for_record','prior_blob':prior,'global_page_credit':0}
    need(isinstance(row,dict) and set(row) == set(expected_row)|{'section'} and
         isinstance(row['section'],str) and row['section'].strip() and
         all(exact(row[k],v) for k,v in expected_row.items()), 'mits_magician_registration')
    need(exact(ptr(live,pointer),row) and list(_registrations(live,identity)).count((identity,'verified'))==1,
         'mits_magician_current_registration')
    need(len(after['verified_source_specific_rule_sections'])==n+1 and
         len(before['verified_source_specific_rule_sections'])==n, 'mits_magician_append_position')
    after['verified_source_specific_rule_sections'].pop()
    need(exact(before,after), 'mits_magician_not_single_append')
    return {'status':'consistent_original_index_artifacts','schema':'mits-magician-p24-index-receipt/v1',
            'index_commit':index,'index_blob':ib,'index_pointer':pointer,'prior_record_blob':prior,
            'independent_custody_attested_by_adapter':False,'predecessor_chain_accepted':False,
            'formal_acceptance':False,'global_pages_advanced':0}
