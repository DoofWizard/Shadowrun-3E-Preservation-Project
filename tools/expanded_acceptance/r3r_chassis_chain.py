"""Read-only diagnostic for the two original FanPro10662 chassis transactions.

The successor has an original index receipt, but no separate archived indexed
manifest. Historical Git bytes corroborate that receipt; they do not restore
its missing archive member or prove independent custody. The bound backend
requires that original snapshot and an independent attestation.
"""
import io
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from archive_adapter import blob, sha, load_json, require
from corporate_download_successor import exact, parent
from index_transition import verify as verify_transition
from validator import Git, parse, ptr, R3R_SHEET_SOURCE as SOURCE

PATH = 'rules/vehicles/r3-revised-chassis-selection-qualifications-p108-109.yml'
MP = SOURCE['manifest']
SID, PDF = SOURCE['id'], SOURCE['sha256']
RID = 'rule.vehicles.r3-revised-chassis-selection-qualifications-p108-109'
KEY = 'chassis_selection_context_correction_2026_11_26'
POINTER = '/verified_semantic_records/100'
LAYOUT = 'r3r-chassis-chain/v1'
SNAPSHOT_BLOB = '4862efc0dced6a97848d731fd3a227ba590466cd'
SEM = ('1bef8ce56ec869feeb2ba889fb64da86e7ce0806', '87efedcad2d0d858e4bb9ed06e00199e51d12c20')
IDX = ('ceeb6f62c3b79636921272031aacd70e18d40c1d', 'b8dfe590a5b6834d9fb28342b890208becd42e5b')
PINS = ('80e053fae35078b118288ff3850ed8d2c18215d1875b12f7e040a33e9c93a18e',
        '69cf3d264e3fb02de1882bc4540c925e2cbff2d217a3de8c7f746fd37ef05a61',
        '1b239bcca5c95e040e36fd3d99e55bddcd58dd50d62cb81641538ff52fd225bc',
        'c82608b615d708bfc72d49bf7a3f7ea277f05ff0818d522755d38af278d55e6c')


def archive(raw, pin, directory, names):
    require(sha(raw) == pin, 'chassis_archive_pin_mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members = z.infolist()
        require(len(members) == len(names)+1 and {m.filename for m in members} == set(names)|{directory}, 'chassis_archive_members')
        require(all(m.is_dir() if m.filename == directory else not m.is_dir() and stat.S_IFMT(m.external_attr >> 16) in (0, stat.S_IFREG) for m in members), 'chassis_archive_type')
        require(sum(m.file_size for m in members) < 32*1024*1024, 'chassis_archive_size')
        return {n:z.read(n) for n in names}


def matching(doc, expected, reason):
    require(isinstance(doc,dict) and all(k in doc and exact(doc[k],v) for k,v in expected.items()), reason)


def append_transition(before_raw, after_raw, live_raw, original, expected):
    before, after, live = map(parse, (before_raw, after_raw, live_raw))
    require(KEY not in before and KEY in after and after_raw.startswith(before_raw) and exact(before,{k:v for k,v in after.items() if k!=KEY}), 'chassis_not_append_only')
    for doc in (before,after,live):
        require(exact(ptr(doc, POINTER),original), 'chassis_prior_registration_changed')
    matching(after[KEY],expected,'chassis_successor_registration_pins')
    require(exact(after[KEY],live.get(KEY)), 'chassis_live_registration_changed')
    # The explicit nested predecessor is historical, not a second current registration.
    from index_transition import _registrations
    identity=(RID,PATH,SEM[1],expected['current_blob'])
    old=((RID,PATH,original['commit'],original['blob']),'verified')
    require(list(_registrations(before,identity))==[old] and list(_registrations(after,identity))==[old,old] and list(_registrations(live,identity))==[old,old], 'chassis_unexpected_registration_alias')


def verify_chain(git, source, archives):
    matching(source,SOURCE,'chassis_source_identity')
    require(len(archives)==4 and git.run('rev-parse','--is-shallow-repository').strip()==b'false','chassis_full_history_and_four_archives_required')
    require(git.run('rev-list','--full-history',git.head,'--',PATH).decode().split()==list(reversed(SEM)), 'chassis_unreviewed_record_history')
    history=[]
    for i,(directory,review) in enumerate((('chassis-journal/','chassis-journal/source-review.txt'),('journal/','review.txt'))):
        sem,idx=SEM[i],IDX[i]
        pre=tuple(directory+n for n in ('baseline.yml','candidate.yml','plan.json'))+(review,)
        post=pre+tuple(directory+n for n in ('verified.json','index-receipt.json'))+((directory+'inspect.json',directory+'indexed-manifest.yml') if i==0 else ('readback.yml',))
        a,b=(archive(archives[2*i+j],PINS[2*i+j],directory,names) for j,names in enumerate((pre,post)))
        require(all(a[n]==b[n] for n in pre) and bool(a[review].strip()),'chassis_prewrite_changed_or_review_missing')
        baseline,raw,plan_raw=(a[n] for n in pre[:3]); plan=load_json(plan_raw)
        confirm,receipt=(load_json(b[directory+n]) for n in ('verified.json','index-receipt.json'))
        git.changed(PATH,sem);git.changed(MP,idx);sp=parent(git,sem)
        require(parent(git,idx)==sem,'chassis_index_not_direct_successor')
        git.ancestor(idx,git.head)
        require(raw==git.read(PATH,sem)==git.read(PATH,idx),'chassis_semantic_readback_mismatch')
        record=parse(raw)
        matching(record,{'id':RID,'source':SID,'printed_pages':'108-109','pdf_pages':'110-111','edition_scope':'FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition','content_class':['rule_exact']},'chassis_record_identity')
        matching(plan,{'protocol':'sr3-gate/v1','status':'preflighted','path':PATH,'source':SID,'pdf_sha256':PDF,'record_id':RID,'printed_pages':'108-109','pdf_pages':'110-111','candidate_sha256':sha(raw),'expected_blob_sha':blob(raw)},'chassis_plan_identity')
        require(exact(confirm,{**plan,'status':'verified','commit_sha':sem,'readback_blob_sha':blob(raw)}),'chassis_confirm_mismatch')
        before_raw,after_raw=git.read(MP,sem),git.read(MP,idx)
        for doc in (parse(before_raw),parse(after_raw),parse(git.read(MP))):
            matching(doc,{'id':SID,'catalog_number':'FanPro10662','publisher':'FanPro','edition':'Shadowrun Third Edition','source_pdf_sha256':PDF,'source_physical_pdf_pages':210,'source_pdf_size_bytes':40997045},'chassis_manifest_identity')
        pins={'baseline_sha256':sha(baseline),'candidate_sha256':sha(raw),'immutable_sha256':plan['immutable_sha256'],'gate':'verified'}
        common={'source':SID,'semantic_commit':sem,'semantic_blob':blob(raw),'index_commit':idx}
        if i==0:
            require(not git.run('ls-tree','-z',sp,'--',PATH),'chassis_first_record_already_exists')
            require(b[directory+'indexed-manifest.yml']==after_raw and exact(load_json(b[directory+'inspect.json']),{'status':'verified','receipt':confirm}),'chassis_original_index_snapshot_or_inspect')
            matching(receipt,{**common,'status':'indexed','record_id':RID,'index_blob':blob(after_raw),'manifest_path':MP,'index_commit_and_live_bytes_match':True,'source_verification_manifest_blob':blob(before_raw),'global_pages_advanced':0,'blob_sha':blob(after_raw),'commit_sha':idx},'chassis_first_index_receipt')
            original=ptr(parse(after_raw),POINTER)
            matching(original,{**pins,'id':RID,'path':PATH,'commit':sem,'blob':blob(raw),'range_printed':[108,109],'range_pdf':[110,111],'content_class':'rule_exact','original_source_sha256':PDF,'contiguous_advance':False},'chassis_first_index_registration')
            verify_transition(Git(git.root,idx),MP,idx,POINTER,(RID,PATH,sem,blob(raw)),parse,ptr,blob)
            first=raw
        else:
            git.ancestor(IDX[0],sp)
            require(first==git.read(PATH,sp) and raw==b['readback.yml']==git.read(PATH),'chassis_successor_predecessor_or_live_bytes')
            matching(receipt,{**common,'path':MP,'index_manifest_blob':blob(after_raw),'commit_exact_content_match':True,'live_exact_content_match':True,'global_page_credit':0},'chassis_successor_index_receipt')
            append_transition(before_raw,after_raw,git.read(MP),original,{**pins,'prior_verified_registration':original,'current_commit':sem,'current_blob':blob(raw),'source_verification_manifest_blob':blob(before_raw),'source_pdf_sha256':PDF,'source_pdf_verification':'source_pdf_hash_verified','acceptance':'coverage_only','new_record_count':0,'global_page_credit':0})
        with tempfile.TemporaryDirectory() as d:
            t=Path(d)
            for n in ('ingestion_gate.py','connector_preflight.py'):(t/n).write_bytes(git.read('tools/ingestion/'+n))
            for n,v in (('baseline.yml',baseline),('candidate.yml',raw),('plan.json',plan_raw)):(t/n).write_bytes(v)
            def gate(*args):return load_json(subprocess.check_output([sys.executable,str(t/'ingestion_gate.py'),*map(str,args)]))
            require(exact(gate('prepare',t/'baseline.yml',t/'candidate.yml',PATH,SID,PDF),plan) and exact(gate('confirm',t/'plan.json',t/'candidate.yml',sem,blob(raw)),confirm),'chassis_gate_recheck')
        history.append(dict(semantic_commit=sem,semantic_blob=blob(raw),semantic_parent=sp,index_commit=idx,index_blob=blob(after_raw),index_pointer=POINTER if i==0 else '/'+KEY,prewrite_sha256=PINS[2*i],confirmed_sha256=PINS[2*i+1],baseline_sha256=sha(baseline),candidate_sha256=sha(raw),original_review_sha256=sha(a[review]),original_index_snapshot_archived=i==0,present_day_prepare_rechecked=True,present_day_confirm_rechecked=True))
    return {'status':'consistent_original_chassis_chain','revisions':history,'independent_custody_verified':False,'formal_acceptance':False,'blockers':['independent_review_required','successor_original_index_snapshot_not_archived','full_original_derived_inventory_required'],'global_pages_advanced':0}


def scope(source, path):
    return path == PATH and isinstance(source,dict) and all(k in source and exact(source[k],v) for k,v in SOURCE.items())


def attest(att, history, snapshot_sha, reviewer, custodian):
    expected={'protocol':'sr3-r3r-chassis-chain-review/v1','source':SID,'source_sha256':PDF,'edition':'SR3','publisher':'FanPro','catalog':'FanPro10662','path':PATH,'record_id':RID,'printed_pages':'108-109','pdf_pages':'110-111','revisions':history,'original_successor_index_snapshot_sha256':snapshot_sha,'baseline_reviewed_independently':True,'candidate_reviewed_independently':True,'nested_text_reviewed':True,'historical_custody_and_chronology_reviewed':True,'all_changed_fields_reviewed':True,'snapshot_original_custody_verified':True,'current_source_local_version_controls':True}
    matching(att,expected,'chassis_independent_review_required')
    names=(reviewer,custodian,att.get('reviewer'))
    require(all(isinstance(n,str) and n.strip() for n in names) and len({n.strip().casefold() for n in names})==3 and isinstance(att.get('original_review_locator'),str) and att['original_review_locator'].strip(),'chassis_independent_review_required')


def bind_chain(git, source, path, transaction, reviewer, custodian, artifact):
    require(scope(source,path) and transaction.get('layout')==LAYOUT,'chassis_layout_or_source_mismatch')
    require('original_successor_index_snapshot' in transaction,'chassis_original_successor_index_snapshot_required')
    require('independent_attestation' in transaction,'chassis_independent_review_required')
    items=transaction.get('original_archives')
    require(isinstance(items,list) and len(items)==4,'chassis_four_original_archives_required')
    snapshot=artifact(transaction['original_successor_index_snapshot'])
    require(blob(snapshot)==SNAPSHOT_BLOB and snapshot==git.read(MP,IDX[1]),'chassis_original_successor_index_snapshot_mismatch')
    d=verify_chain(git,source,[artifact(item) for item in items])
    attest(load_json(artifact(transaction['independent_attestation'])),d['revisions'],sha(snapshot),reviewer,custodian)
    d.update(status='consistent_independently_bound_chassis_chain',layout=LAYOUT,independent_custody_verified=True,original_successor_index_snapshot_sha256=sha(snapshot),blockers=['full_original_derived_inventory_required'])
    return parse(git.read(PATH)),d
