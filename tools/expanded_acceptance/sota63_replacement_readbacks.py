"""Validate the retained SOTA63 December 1 replacement readback receipts.

Read-only index evidence, not original editorial or predecessor custody proof.
The standard expanded validator still requires all other original artifacts.
"""
import copy
import json
import re
from inline_index_receipt import blob, digest, pairs, require
from index_transition import _identity, _gate, _registrations

MANIFEST = 'sources/manifests/StateOfTheArt2063.yml'
SOURCE = 'source.fanpro-10664'
PDF_SHA = 'a49f6c0030ed18e8541a7d45ca2a263ada608e6a22689287a4d234caa471265a'
PROTECTIVE = 'rules/genetech/immunization-and-protective-agents.yml'
PSYCHOMETRY = 'options/magic/metamagic-psychometry.yml'
SCOPES = {
    PROTECTIVE: ('rule.genetech.immunization-and-protective-agents', [29,30], [30,31], 'rule_exact'),
    PSYCHOMETRY: ('option.magic.metamagic-psychometry', [49,50], [50,51], 'character_option'),
}
NESTED = {'semantic','index','source','global_pages_advanced','formal_acceptance'}
FLAT = {'semantic_commit','semantic_blob','semantic_bytes','semantic_exact_commit_and_main_readback',
        'index_commit','index_blob','index_bytes','index_exact_commit_and_main_readback',
        'index_commit_changed_paths','global_pages_advanced'}
POINTER_PREFIX = '/postscan_verified_mechanics_recovery/verified_semantic_records/'


def typed(a, b):
    return json.dumps(a, sort_keys=True, ensure_ascii=False, allow_nan=False) == json.dumps(b, sort_keys=True, ensure_ascii=False, allow_nan=False)


def pin(v, n=40):
    return isinstance(v, str) and re.fullmatch('[0-9a-f]{%d}' % n, v) is not None


def applies(manifest_path, receipt, confirm):
    return (manifest_path == MANIFEST and isinstance(confirm, dict) and confirm.get('path') in SCOPES
            and isinstance(receipt, dict) and (set(receipt) == NESTED or set(receipt) == FLAT))


def folios(span):
    return f'{span[0]}-{span[1]}'


def verify(git, receipt, receipt_raw, snapshot, transaction, transition, parse, ptr):
    c = transaction.get('confirm', {})
    path = c.get('path')
    require(applies(MANIFEST, receipt, c) and typed(json.loads(receipt_raw, object_pairs_hook=pairs), receipt),
            'sota63_replacement_receipt_scope')
    rid, printed, pdf, cls = SCOPES[path]
    require(all(typed(c.get(k), v) for k,v in {
        'protocol':'sr3-gate/v1','status':'verified','source':SOURCE,'pdf_sha256':PDF_SHA,
        'path':path,'record_id':rid,'printed_pages':folios(printed),'pdf_pages':folios(pdf)}.items()),
        'sota63_replacement_confirm_scope')
    sc, sb = c.get('commit_sha'), c.get('readback_blob_sha')
    require(pin(sc) and pin(sb) and c.get('expected_blob_sha') == sb and
            pin(c.get('candidate_sha256'),64) and pin(c.get('immutable_sha256'),64),
            'sota63_replacement_confirm_pins')
    require(type(receipt['global_pages_advanced']) is int and receipt['global_pages_advanced'] == 0,
            'sota63_replacement_page_credit')
    if set(receipt) == NESTED:
        require(receipt['source'] == SOURCE and receipt['formal_acceptance'] is False,
                'sota63_replacement_source_or_acceptance')
        sr, ir = receipt['semantic'],receipt['index']
        flag = 'exact_pinned_commit_and_live_main_utf8_git_sha1'
        require(isinstance(sr,dict) and isinstance(ir,dict) and
                set(sr) == {'commit','blob','bytes',flag} and
                set(ir) == {'commit','blob','bytes',flag,'only_manifest_registration_commit_and_blob_changed'} and
                sr[flag] is True and ir[flag] is True and
                ir['only_manifest_registration_commit_and_blob_changed'] is True,
                'sota63_replacement_nested_readback')
        sem, sem_blob, sem_count = sr['commit'], sr['blob'], sr['bytes']
        index, ib, index_count = ir['commit'], ir['blob'], ir['bytes']
        schema = 'sota63-replacement-nested-readbacks/v1'
    else:
        require(path == PSYCHOMETRY and receipt['semantic_exact_commit_and_main_readback'] is True and
                receipt['index_exact_commit_and_main_readback'] is True and
                typed(receipt['index_commit_changed_paths'],[MANIFEST]), 'sota63_replacement_flat_readback')
        sem, sem_blob, sem_count = (receipt[k] for k in ('semantic_commit','semantic_blob','semantic_bytes'))
        index, ib, index_count = (receipt[k] for k in ('index_commit','index_blob','index_bytes'))
        schema = 'sota63-replacement-flat-readbacks/v1'
    require((sem,sem_blob) == (sc,sb) and pin(index) and pin(ib) and
            type(sem_count) is int and type(index_count) is int and
            index_count == len(snapshot) and blob(snapshot) == ib,
            'sota63_replacement_readback_identity')
    require(transition.get('status') == 'new_or_changed_verified_registration' and
            transition.get('index_commit') == transaction.get('index_commit') == index and
            type(transition.get('prior_same_record_registrations')) is int and
            transition['prior_same_record_registrations'] == 1,
            'sota63_replacement_actual_transition')
    parent, pointer = transition.get('index_parent'), transition.get('index_pointer')
    require(pin(parent) and isinstance(pointer,str) and re.fullmatch(re.escape(POINTER_PREFIX)+r'(0|[1-9][0-9]*)',pointer),
            'sota63_replacement_transition_location')
    git.changed(path,sc); git.changed(MANIFEST,index)
    git.ancestor(sc,parent); git.ancestor(index,git.head)
    require(git.run('rev-list','--parents','-n','1',index).decode().split() == [index,parent],
            'sota63_replacement_index_parent')
    raw = git.read(path,sc)
    require(len(raw) == sem_count and blob(raw) == sb and digest(raw) == c['candidate_sha256'] and
            git.read(path,parent) == git.read(path,index) == raw and snapshot == git.read(MANIFEST,index),
            'sota63_replacement_actual_bytes')
    rec = parse(raw)
    require(all(typed(rec.get(k),v) for k,v in {'id':rid,'source':SOURCE,
            'content_class':[cls],'printed_pages':folios(printed),'pdf_pages':folios(pdf)}.items()),
            'sota63_replacement_record_scope')
    before, after = parse(git.read(MANIFEST,parent)),parse(snapshot)
    identity = {'id':SOURCE,'source_pdf_sha256':PDF_SHA,'catalog_number':'FanPro10664',
                'publisher':'FanPro','edition':'SR3'}
    require(all(all(typed(doc.get(k),v) for k,v in identity.items()) for doc in (before,after)),
            'sota63_replacement_manifest_identity')
    old, new = ptr(before,pointer),ptr(after,pointer)
    expected = {'id':rid,'path':path,'range_printed':printed,'range_pdf':pdf,'content_class':cls,
                'commit':sc,'blob':sb,'gate':'verified','contiguous_advance':False}
    require(isinstance(old,dict) and typed(new,expected) and pin(old.get('commit')) and pin(old.get('blob')) and
            old['commit'] != sc and old['blob'] != sb and typed(old,{**expected,'commit':old['commit'],'blob':old['blob']}),
            'sota63_replacement_registration')
    for doc, entry in ((before,old),(after,new)):
        rows = doc['postscan_verified_mechanics_recovery']['verified_semantic_records']
        require(doc['postscan_verified_mechanics_recovery']['source_pdf_sha256'] == PDF_SHA and
                sum(isinstance(e,dict) and (e.get('id') == rid or e.get('path') == path) for e in rows) == 1 and
                list(_registrations(doc,_identity(entry))) == [(_identity(entry),_gate(entry))],
                'sota63_replacement_duplicate_registration')
    reverted = copy.deepcopy(after)
    ptr(reverted,pointer).update(commit=old['commit'],blob=old['blob'])
    require(typed(reverted,before),'sota63_replacement_unrelated_manifest_change')
    parents = git.run('rev-list','--parents','-n','1',sc).decode().split()
    require(len(parents) == 2 and parents[0] == sc,'sota63_replacement_semantic_parent')
    git.ancestor(old['commit'],parents[1]); git.ancestor(parents[1],sc)
    prior = git.read(path,old['commit'])
    require(blob(prior) == old['blob'] and git.read(path,parents[1]) == prior,
            'sota63_replacement_predecessor_bytes')
    return {'status':'consistent_original_index_artifacts','schema':schema,'index_commit':index,
            'index_blob':ib,'index_pointer':pointer,'receipt_sha256':digest(receipt_raw),
            'snapshot_sha256':digest(snapshot),'semantic_commit':sc,'semantic_blob':sb,
            'predecessor_commit':old['commit'],'predecessor_blob':old['blob'],
            'receipt_prior_blob_checked':False,'actual_predecessor_bytes_checked':True,
            'predecessor_original_custody_verified':False,'independent_custody_attested_by_adapter':False,
            'formal_acceptance':False,'global_pages_advanced':0}
