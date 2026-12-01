"""Read-only verifier for the three observed 2026-12-01 MitS spirit staged archives.

This verifies actual history, not independent review/custody or book acceptance.
The earlier ungated entity imports are not certified. A separate attestation
and complete original inventory are still required before any acceptance.
"""
import io
import re
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from mits_compact_receipt import SOURCE, SOURCE_SHA, MANIFEST, blob, sha, exact, load, parse, need
from mits_elemental_acceptance import IDENTITY, LIST, append_only, parent, pointer
from index_transition import verify as transition, _registrations

SCOPES = {
    'entities/spirits/watcher.yml': ('entity.spirit.watcher', '7031ffc5a43709ac9b1c25d4bdfb0f93e13afd5e', '13b86fe91c84cac64eb587a6f790934f3b1a3ef1', 'a68e0a415e4ad7d38b171b3a5a0c37bb37f2f479', '98-102', '99-103', [98,100,101,102]),
    'entities/spirits/ally.yml': ('entity.spirit.ally', 'dbc421924b6b04f513287e30822cbaa59b7e9ba2', 'cc414c3e9adf0163ea4ab8c912b85cd10a1aa5ea', '453db813bfa4e1c1128b2e9584965ef478869642', '107-111', '108-112', [107,110,111]),
    'entities/spirits/great-form.yml': ('entity.spirit.great-form', '5e338d2eb1d9f4ba485039891a4ea5e234e9f185', 'dbda70f3cd039e7f1be6ee13a05a7d62c306adc9', 'a8999c937da1bd41caf650e79aa72b188b43372b', '107', '108', [107]),
}
EXTENDED_SCOPES = {
    'entities/spirits/free-spirit.yml': ('entity.spirit.free-spirit', 'f8a0d0c0e1749b86bbcc84f7f783a6c92e6d55b4', '912b87b5d463b50119bc405b3e9033c0f8a6f769', '92f005485fe0600c610b00186f664a6c9d7fec5d', '113-114', '114-115', [113,114]),
    'entities/spirits/insect-queen-mother.yml': ('entity.spirit.insect-queen-mother', 'a515fa23cee2850c78be5b669287c8bf4d9b15e3', 'aca27e56d82dab5df39269fd8dea476cc422573c', '8846f8425858ada3806a5ceee789b6c5badbd857', '130-132', '131-133', [130,131,132]),
    'entities/spirits/loa.yml': ('entity.spirit.loa', '80bb2bc954f90f336654766426c7b82c970984bd', 'bd1d067199f4b317ccea41cd0e3af8bd6c3ee7be', '6d4ff365cd2b84a52814cb46350456268d3314c9', '102-103', '103-104', [102,103]),
}
ALL_SCOPES = {**SCOPES, **EXTENDED_SCOPES}
# Exact observed unrelated intervening write and unrelated loa-subtype mentions.
FREE_INDEX_PARENT = '92748e73c7623f5daeccd22ce489bbbeef62939d'
LOA_SUBTYPE_MENTIONS = ['c3f5cb3765a69a0a415c06b90390540669e93f68', 'f53d09a67924156f6f14105c293662b872df70c3', 'a99594969de184612721d691c42e140c83907362']
LAYOUT = 'mits-spirit-staged/v1'


def scope(source, path):
    return (isinstance(source, dict) and isinstance(path, str) and path in ALL_SCOPES and
            all(k in source and exact(source[k],v) for k,v in IDENTITY.items()))


PRE = {'stage.json', 'baseline.yml', 'candidate.yml', 'preflight.json', 'review.json', 'journal/baseline.yml', 'journal/candidate.yml', 'journal/plan.json'}
POST = PRE | {'confirm.json', 'index-addition.yml', 'source-verify-after.json', 'index.json', 'manifest-candidate.yml'}


def archive(raw, digest, members):
    need(sha(raw) == digest, 'spirit_staged_archive_pin_mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos = z.infolist()
        names = [x.filename for x in infos]
        need(len(names) == len(set(names)) and set(names) == members, 'spirit_staged_members_mismatch')
        need(sum(i.file_size for i in infos) <= 32*1024*1024, 'spirit_staged_archive_size')
        need(all(not PurePosixPath(i.filename).is_absolute() and '..' not in PurePosixPath(i.filename).parts and ((i.filename == 'journal/' and i.is_dir() and i.file_size == 0 and stat.S_IFMT(i.external_attr >> 16) == stat.S_IFDIR) or (not i.is_dir() and stat.S_IFMT(i.external_attr >> 16) in (0,stat.S_IFREG))) for i in infos), 'spirit_staged_unsafe_member')
        return {n:z.read(n) for n in names}


def check_archives(pre, post, pre_sha, post_sha, path):
    need(path in ALL_SCOPES, 'spirit_staged_unsupported_path')
    rid, _, sem, idx, pp, pdf, reviewed = ALL_SCOPES[path]
    extended = path in EXTENDED_SCOPES
    extra = {'prior.yml','journal/'} if extended else set()
    a,b = archive(pre,pre_sha,PRE | extra),archive(post,post_sha,POST | extra)
    need(all(a[n] == b[n] for n in PRE | extra), 'spirit_staged_prewrite_changed')
    for n in ('baseline.yml','candidate.yml'):
        need(a[n] == a['journal/'+n], 'spirit_staged_duplicate_member_mismatch')
    base, raw = a['baseline.yml'],a['candidate.yml']
    r = parse(raw)
    need(all(exact(r.get(k),v) for k,v in {'id':rid,'source':SOURCE,'printed_pages':pp,'pdf_pages':pdf,'edition_scope':'SR3','content_class':['rule_exact']}.items()), 'spirit_staged_source_identity')
    plan, confirm = load(a['journal/plan.json']),load(b['confirm.json'])
    expected = {'protocol':'sr3-gate/v1','status':'preflighted','source':SOURCE,'pdf_sha256':SOURCE_SHA,'path':path,'record_id':rid,'printed_pages':pp,'pdf_pages':pdf,'candidate_sha256':sha(raw),'expected_blob_sha':blob(raw)}
    need(all(exact(plan.get(k),v) for k,v in expected.items()), 'spirit_staged_plan_mismatch')
    need(exact(confirm,{**plan,'status':'verified','commit_sha':sem,'readback_blob_sha':blob(raw)}), 'spirit_staged_confirm_mismatch')
    stage, preflight = load(a['stage.json']),load(a['preflight.json'])
    need(stage.get('status')=='staged' and stage.get('baseline_sha256')==sha(base) and exact(stage.get('plan'),plan), 'spirit_staged_stage_mismatch')
    need(all(exact(preflight.get(k),v) for k,v in {'status':'pass','baseline_file_sha256':sha(base),'candidate_file_sha256':sha(raw),'immutable_sha256':plan['immutable_sha256'],'record_id':rid,'content_class':'rule_exact'}.items()), 'spirit_staged_preflight_mismatch')
    rev = load(a['review.json'])
    label = 'FASA7907 Magic in the Shadows, Shadowrun Third Edition, FASA Corporation' if extended else 'FASA7907 Magic in the Shadows, SR3, FASA Corporation'
    prefix = '' if extended else 'reviewed_'
    need(rev.get('source')==label and exact(rev.get(prefix+'printed_pages'),reviewed) and exact(rev.get(prefix+'pdf_pages'),[p+1 for p in reviewed]) and bool(rev.get('review')), 'spirit_staged_review_scope')
    need(((not extended or path == 'entities/spirits/loa.yml') and 'source_sha256' not in rev) or rev.get('source_sha256')==SOURCE_SHA, 'spirit_staged_review_source_hash')
    if extended:
        need(blob(a['prior.yml'])==rev.get('prior_blob'), 'spirit_staged_archived_prior_mismatch')
    verify = load(b['source-verify-after.json'])
    need(verify.get('status')=='source_pdf_hash_verified' and verify.get('sha256')==SOURCE_SHA and verify.get('source')==SOURCE, 'spirit_staged_source_verify_receipt')
    snapshot = b['manifest-candidate.yml']
    receipt = load(b['index.json'])
    expected_receipt = {'semantic_commit':sem,'semantic_blob':blob(raw),'exact_semantic_readback':True,'index_commit':idx,'manifest_blob':blob(snapshot),'exact_manifest_readback':True,'manifest_bytes':len(snapshot)}
    if extended:
        rows = parse(snapshot)[LIST]
        expected_receipt.update(manifest_sha256=sha(snapshot),registrations=len(rows),distinct_paths=len({r['path'] for r in rows}),global_page_credit=0)
    need(exact(receipt,expected_receipt), 'spirit_staged_index_receipt_mismatch')
    add = parse(b['index-addition.yml'])
    need(isinstance(add,list) and len(add)==1, 'spirit_staged_index_addition_mismatch')
    row = add[0]
    def span(v):
        x=[int(t) for t in v.split('-')]; return [x[0],x[-1]]
    expected_row = {'record_id':rid,'path':path,'commit':sem,'blob':blob(raw),'gate':'verified','source_sha256':SOURCE_SHA,'candidate_sha256':sha(raw),'immutable_sha256':plan['immutable_sha256'],'range_printed':span(pp),'range_pdf':span(pdf),'global_page_credit':0,'prior_blob':rev['prior_blob'],'original_image_review':'complete_for_record'}
    need(all(exact(row.get(k),v) for k,v in expected_row.items()), 'spirit_staged_registration_mismatch')
    return a,b,r,row,plan,confirm,rev


def verify_history(git, source, path, pre, post, pre_sha, post_sha):
    need(scope(source,path), 'spirit_staged_scope_mismatch')
    rid, prior, sem, idx, _, _, _ = ALL_SCOPES[path]
    a,b,record,row,plan,confirm,rev = check_archives(pre,post,pre_sha,post_sha,path)
    need(git.run('rev-parse','--is-shallow-repository').strip()==b'false', 'spirit_staged_full_history_required')
    for p,c in ((path,prior),(path,sem),(MANIFEST,idx)): git.changed(p,c)
    git.ancestor(prior,sem); git.ancestor(sem,idx); git.ancestor(idx,git.head)
    need(git.run('rev-list','--full-history',git.head,'--',path).decode().split()==[sem,prior], 'spirit_staged_unreviewed_revision')
    index_parent = parent(git,idx)
    if path == 'entities/spirits/free-spirit.yml':
        need(index_parent==FREE_INDEX_PARENT and parent(git,index_parent)==sem, 'spirit_staged_index_parent')
        git.changed('rules/corporate/corporate-download-ratings.yml',index_parent)
        need(git.read(MANIFEST,index_parent)==git.read(MANIFEST,sem) and git.read(path,index_parent)==git.read(path,sem), 'spirit_staged_intervening_change')
    else:
        need(index_parent==sem, 'spirit_staged_index_parent')
    prior_raw = git.read(path,parent(git,sem))
    need(prior_raw==git.read(path,prior) and blob(prior_raw)==rev['prior_blob'], 'spirit_staged_predecessor_mismatch')
    if path in EXTENDED_SCOPES:
        need(a['prior.yml']==prior_raw and not git.run('ls-tree','-z',parent(git,prior),'--',path), 'spirit_staged_archived_prior_mismatch')
    predecessor_record = parse(prior_raw)
    need(predecessor_record.get('id')==rid and predecessor_record.get('effective',{}).get('source')==SOURCE and all(x.get('source')==SOURCE for x in predecessor_record.get('sources',[])) and bool(predecessor_record.get('sources')), 'spirit_staged_predecessor_source_mismatch')
    need(a['candidate.yml']==git.read(path,sem)==git.read(path), 'spirit_staged_semantic_readback')
    need(b['manifest-candidate.yml']==git.read(MANIFEST,idx), 'spirit_staged_manifest_readback')
    old,new,live = map(parse,(git.read(MANIFEST,sem),git.read(MANIFEST,idx),git.read(MANIFEST)))
    for m in (old,new,live):
        need(all(exact(m.get(k),v) for k,v in {'id':SOURCE,'source_pdf_sha256':SOURCE_SHA,'catalog_number':'FASA7907','edition':'SR3','publisher':'FASA Corporation'}.items()), 'spirit_staged_manifest_source_identity')
    key='/'+LIST+'/'+str(len(old[LIST])); append_only(old,new,key)
    need(exact(pointer(new,key),row) and exact(pointer(live,key),row), 'spirit_staged_registered_row_changed')
    identity=(rid,path,sem,blob(a['candidate.yml']))
    t=transition(git,MANIFEST,idx,key,identity,parse,pointer,blob)
    need(t['prior_same_record_registrations']==0 and list(_registrations(live,identity))==[(identity,'verified')], 'spirit_staged_prior_or_duplicate_registration')
    prior_mentions = git.run('log','--full-history','--format=%H','-G',re.escape(path)+'|'+re.escape(rid),parent(git,sem),'--',MANIFEST).decode().split()
    if path == 'entities/spirits/loa.yml':
        need(prior_mentions==LOA_SUBTYPE_MENTIONS, 'spirit_staged_prior_manifest_history_requires_review')
        for c in prior_mentions:
            need(not list(_registrations(parse(git.read(MANIFEST,c)),identity)), 'spirit_staged_prior_manifest_history_requires_review')
    else:
        need(not prior_mentions, 'spirit_staged_prior_manifest_history_requires_review')
    # The actual original importer was ungated. Do not treat it as a historical
    # accepted version or assume the archive establishes independent chronology.
    with tempfile.TemporaryDirectory() as d:
        q=Path(d)
        for n in ('ingestion_gate.py','connector_preflight.py'): (q/n).write_bytes(git.read('tools/ingestion/'+n))
        for n in ('baseline.yml','candidate.yml','plan.json'): (q/n).write_bytes(a['journal/'+n])
        def gate(*args): return load(subprocess.check_output([sys.executable,str(q/'ingestion_gate.py'),*map(str,args)]))
        need(exact(gate('prepare',q/'baseline.yml',q/'candidate.yml',path,SOURCE,SOURCE_SHA),plan),'spirit_staged_prepare_recheck')
        need(exact(gate('confirm',q/'plan.json',q/'candidate.yml',sem,identity[3]),confirm),'spirit_staged_confirm_recheck')
    history={'path':path,'record_id':rid,'predecessor_commit':prior,'predecessor_blob':blob(prior_raw),'semantic_commit':sem,'semantic_blob':identity[3],'index_commit':idx,'index_blob':blob(b['manifest-candidate.yml']),'parent_manifest_blob':blob(git.read(MANIFEST,sem)),'index_pointer':key,'baseline_sha256':sha(a['baseline.yml']),'candidate_sha256':sha(a['candidate.yml']),'review_sha256':sha(a['review.json']),'prewrite_sha256':pre_sha,'confirmed_sha256':post_sha}
    if path in EXTENDED_SCOPES:
        history['index_parent'] = index_parent
        history['original_review_source_hash_present'] = 'source_sha256' in rev
    return {'status':'BLOCKED','reason':'independent_custody_and_original_inventory_required','history':history,'transition':t,'present_day_prepare_rechecked':True,'present_day_confirm_rechecked':True,'legacy_predecessor_accepted':False,'formal_acceptance':False,'global_pages_advanced':0}


def verify_attestation(att, history, inventory_reviewer, custodian):
    # A real independent witness must attest to the original chronology and
    # source-local revision, not merely approve a currently matching scalar.
    expected = {'protocol': 'sr3-mits-spirit-staged-review/v1', 'source': SOURCE,
                'source_sha256': SOURCE_SHA, 'edition': 'SR3', 'catalog': 'FASA7907',
                'publisher': 'FASA Corporation', 'history': history,
                'baseline_reviewed_independently': True, 'candidate_reviewed_independently': True,
                'nested_text_reviewed': True, 'all_changed_fields_reviewed': True,
                'historical_custody_and_chronology_reviewed': True,
                'legacy_predecessor_scope_reviewed': True, 'legacy_predecessor_not_certified': True,
                'same_edition_confirmed': True, 'current_controls': True}
    need(isinstance(att, dict) and all(k in att and exact(att[k],v) for k,v in expected.items()) and
         isinstance(inventory_reviewer,str) and inventory_reviewer.strip() and
         isinstance(custodian,str) and custodian.strip() and
         inventory_reviewer.strip().casefold()!=custodian.strip().casefold() and
         isinstance(att.get('reviewer'),str) and att['reviewer'].strip() and
         att['reviewer'].strip().casefold() not in (inventory_reviewer.strip().casefold(),custodian.strip().casefold()) and
         isinstance(att.get('original_review_locator'),str) and att['original_review_locator'].strip(),
         'spirit_staged_independent_custody_and_predecessor_review_required')


def bind(git, source, path, transaction, inventory_reviewer, custodian, artifact):
    need(scope(source,path) and transaction.get('layout')==LAYOUT,'spirit_staged_layout_or_source_mismatch')
    need('independent_attestation' in transaction,'spirit_staged_independent_custody_and_predecessor_review_required')
    att = load(artifact(transaction['independent_attestation']))
    pre,post = transaction['prewrite_archive'],transaction['confirmed_archive']
    d = verify_history(git,source,path,artifact(pre),artifact(post),pre['sha256'],post['sha256'])
    verify_attestation(att,d['history'],inventory_reviewer,custodian)
    record = parse(git.read(path))
    d['status']='consistent_independently_bound_spirit_history'
    d['layout']=LAYOUT
    d.pop('reason',None)
    return record,d
