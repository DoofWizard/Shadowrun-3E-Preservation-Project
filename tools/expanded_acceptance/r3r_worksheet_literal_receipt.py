"""Source-pinned physical-only vehicle worksheet literal and original receipt adapter.

No custody or acceptance is issued here; the outer validator must prove the
independent editorial review, exact historical commits, and original source.
"""
import io
import json
import re
import zipfile
from inline_index_receipt import require, artifact, blob, digest, pairs
from r3r_vehicle_sheet import SOURCE, LABEL, GROUPS, page_identity, typed

PATH = 'rules/vehicles/r3-revised-vehicle-worksheet-bindings-pdf208.yml'
ID = 'rule.vehicles.r3-revised-vehicle-worksheet-bindings-pdf208'
POINTERS = {'Maintenance Cost': '/data/maintenance_cost_literal',
            'Vehicle Condition Monitor Modifiers': '/data/monitor_modifiers_literal',
            'Vehicle Condition Monitor Destroyed': '/data/destroyed_annotation'}
REFERENCES = [
    ('rules/vehicles/r3-revised-maintenance-overhead-qualifications-p28-29.yml', '3839457806574eabe8063930a868244059bdea8d', 'full maintenance formula qualifications'),
    ('rules/vehicles/sr3-core-impact-crash-numeric-p147-148.yml', '319a103aeadb5df673ebc1166a4eda322fcb276e', 'existing vehicle damage modifiers and Crash Test triggers and procedure'),
    ('rules/vehicles/r3-revised-vehicle-condition-thresholds-pdf208.yml', '94c4ebaeef6c1a0b7687bfb8a5c486370b0f2e38', 'existing exact worksheet threshold positions'),
]
MAINTENANCE_SCOPE = ('The worksheet adds the two terms. It does not specify rounding, the stress period or the cost basis in that formula. '
                     'The full printed p29/PDF31 maintenance rule supplies those qualifications; the worksheet does not replace them.')
DISPOSITION = ('Preserve the literal worksheet fields and link their existing operative rules. NA is the displayed Light speed reduction entry, '
               'not a new arithmetic modifier. Destroyed is annotated Crash Test; do not create another crash procedure or apply the modifiers twice.')
SCOPE = ('FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG, '
         'original unnumbered Vehicle Record Sheet PDF208.')
PRE = {'journal/baseline.yml', 'journal/candidate.yml', 'journal/plan.json',
       'journal/source-review.txt', 'stage.json'}
RECEIPT_FIELDS = {'status', 'source', 'record_id', 'semantic_commit', 'semantic_blob',
    'index_commit', 'index_blob', 'manifest_path', 'index_pointer',
    'index_commit_and_live_bytes_match', 'source_verification_manifest_blob',
    'prewrite_archive_sha256', 'global_pages_advanced', 'formal_acceptance',
    'new_source_literal_groups', 'new_effective_mechanical_fields', 'manifest_sha256', 'previous_prewrite_retrieved_byte_identically'}


def record_matches(source, path, record):
    if path != PATH or not all(type(source.get(k)) is type(v) and source.get(k) == v for k,v in SOURCE.items()):
        return False
    data = record.get('data', {})
    pub, loc = data.get('publication', {}), data.get('source_location', {})
    return (record.get('source') == SOURCE['id'] and record.get('id') == ID and
            record.get('edition_scope') == SCOPE and record.get('printed_pages') == LABEL and
            record.get('pdf_pages') == '208' and record.get('content_class') == ['rule_exact'] and
            pub == {'title':'Rigger 3 Revised', 'publisher':'FanPro', 'catalog_number':'FanPro10662',
                    'edition':'Shadowrun Third Edition', 'source_pdf_sha256':SOURCE['sha256']} and
            typed(loc) == typed({'printed_folio':None, 'physical_pdf_page':208,
                                 'heading':'Vehicle Record Sheet'}) and
            all(typed(data.get(pointer.rsplit('/',1)[1])) == typed(GROUPS[heading])
                for heading,pointer in POINTERS.items()) and
            typed(data.get('existing_bindings')) == typed([dict(path=p,blob=b,relation=r) for p,b,r in REFERENCES]) and
            data.get('maintenance_scope') == MAINTENANCE_SCOPE and data.get('disposition') == DISPOSITION)


def binding_matches(source, page, field, binding):
    heading = field.get('heading')
    return (page_identity(source, page) and isinstance(heading,str) and heading in POINTERS and
            field.get('class') == 'rule_exact' and field.get('kind') in ('row','rule') and
            field.get('lineage') == 'sr3_effective' and typed(field.get('value')) == typed(GROUPS[heading]) and
            binding.get('mode','source_local') == 'source_local' and binding.get('path') == PATH and
            binding.get('pointer') == POINTERS[heading])


def verify(git, receipt, receipt_raw, snapshot, transaction, transition, parse):
    """Verify only the exact observed append-only physical-208 receipt schema."""
    need = lambda ok, why: require(ok, 'r3r_worksheet_literals_' + why)
    confirm = transaction['confirm']
    need(set(receipt) == RECEIPT_FIELDS and receipt['status'] == 'indexed' and
         receipt['source'] == SOURCE['id'] and receipt['record_id'] == ID and
         receipt['manifest_path'] == SOURCE['manifest'], 'receipt_scope')
    need(receipt['index_commit_and_live_bytes_match'] is True and
         receipt['previous_prewrite_retrieved_byte_identically'] is True and
         receipt['formal_acceptance'] is False and type(receipt['global_pages_advanced']) is int and
         receipt['global_pages_advanced'] == 0 and type(receipt['new_source_literal_groups']) is int and receipt['new_source_literal_groups'] == 3 and
         type(receipt['new_effective_mechanical_fields']) is int and receipt['new_effective_mechanical_fields'] == 0 and
         receipt['manifest_sha256'] == digest(snapshot), 'scope_or_credit')
    need((confirm.get('protocol'), confirm.get('status'), confirm.get('source'), confirm.get('pdf_sha256'),
          confirm.get('path'), confirm.get('record_id'), confirm.get('printed_pages'), confirm.get('pdf_pages')) ==
         ('sr3-gate/v1','verified',SOURCE['id'],SOURCE['sha256'],PATH,ID,LABEL,'208'), 'confirm_scope')
    sc, sb, ic = confirm['commit_sha'], confirm['readback_blob_sha'], transaction['index_commit']
    need(all(isinstance(x,str) and re.fullmatch('[a-f0-9]{40}',x) for x in (sc,sb,ic)), 'full_pins')
    need(confirm['expected_blob_sha'] == sb and (receipt['semantic_commit'],receipt['semantic_blob'],
         receipt['index_commit'],receipt['index_blob']) == (sc,sb,ic,blob(snapshot)), 'receipt_pins')
    need(transition['status'] == 'new_or_changed_verified_registration' and transition['index_commit'] == ic and
         transition['index_parent'] == sc and transition['index_pointer'] == receipt['index_pointer'], 'transition')
    before_raw = git.read(SOURCE['manifest'], sc)
    need(blob(before_raw) == receipt['source_verification_manifest_blob'] and
         snapshot == git.read(SOURCE['manifest'], ic), 'manifest_bytes')
    before, after = parse(before_raw), parse(snapshot)
    identity = {'id':SOURCE['id'],'source_pdf_sha256':SOURCE['sha256'],'catalog_number':'FanPro10662',
                'edition':'Shadowrun Third Edition','publisher':'FanPro'}
    need(all(all(m.get(k)==v for k,v in identity.items()) for m in (before,after)), 'manifest_identity')
    regs = 'verified_semantic_records'
    old,new = before[regs],after[regs]
    need(isinstance(old,list) and isinstance(new,list) and len(new)==len(old)+1 and
         typed(new[:-1])==typed(old) and typed({k:v for k,v in before.items() if k!=regs})==
         typed({k:v for k,v in after.items() if k!=regs}), 'not_single_append')
    need(not any(r.get('id')==ID or r.get('path')==PATH for r in old) and
         receipt['index_pointer']==f'/{regs}/{len(old)}', 'registration_identity')
    journal = transaction['prewrite_journal_artifact']
    baseline,candidate,plan_raw = (artifact(journal[k]) for k in ('baseline','candidate','plan'))
    plan=json.loads(plan_raw,object_pairs_hook=pairs)
    need(plan==transaction['plan'] and confirm=={**plan,'status':'verified','commit_sha':sc,'readback_blob_sha':sb}, 'plan_confirm')
    need(digest(baseline)==transaction['baseline_sha256'] and digest(candidate)==confirm['candidate_sha256'] and
         blob(candidate)==sb and candidate==git.read(PATH,sc)==git.read(PATH), 'journal_bytes')
    need(record_matches(SOURCE,PATH,parse(candidate)), 'record_scope')
    for path,pinned,_ in REFERENCES:
        need(blob(git.read(path,sc)) == pinned and blob(git.read(path)) == pinned, 'reference_blob_mismatch')
    expected={'id':ID,'path':PATH,'range_printed':[],'range_pdf':[208,208],'original_printed_pages':LABEL,
        'content_class':'rule_exact','commit':sc,'blob':sb,'baseline_sha256':digest(baseline),
        'candidate_sha256':digest(candidate),'immutable_sha256':confirm['immutable_sha256'],
        'original_source_sha256':SOURCE['sha256'],'gate':'verified','contiguous_advance':False}
    need(typed(new[-1])==typed(expected), 'registration_fields')
    # This original receipt pins the *entire* prewrite ZIP, not merely its
    # candidate. Require the actual archived bytes and exact member equality.
    raw=artifact(transaction.get('historical_prewrite_archive_artifact'))
    need(digest(raw)==receipt['prewrite_archive_sha256'], 'prewrite_zip_pin')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members=z.infolist()
        need(len(members)==len(PRE) and set(x.filename for x in members)==PRE and
             sum(x.file_size for x in members)<=4*1024*1024, 'prewrite_members')
        need(z.read('journal/baseline.yml')==baseline and z.read('journal/candidate.yml')==candidate and
             z.read('journal/plan.json')==plan_raw and bool(z.read('journal/source-review.txt').strip()), 'prewrite_member_bytes')
        stage=json.loads(z.read('stage.json'),object_pairs_hook=pairs)
        need(stage == {'status':'staged','journal':'journal','baseline_sha256':digest(baseline),'plan':plan}, 'stage_binding')
    return {'status':'consistent_original_index_artifacts','schema':'r3r-vehicle-worksheet-literal-index-receipt/v1',
            'index_commit':ic,'index_blob':blob(snapshot),'receipt_sha256':digest(receipt_raw),
            'snapshot_sha256':digest(snapshot),'receipt_prior_blob':blob(before_raw),
            'receipt_prior_blob_checked':True,'prewrite_archive_sha256':digest(raw),'formal_acceptance':False}
