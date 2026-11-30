"""Read-only original equipment successor-chain binding for FASA7125."""
import io
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from archive_adapter import blob, sha, load_json, require
from corporate_download_binding import SOURCE as SOURCE_IDENTITY, EQUIPMENT as PATH
from corporate_download_successor import exact, parent, PRE

LAYOUT = 'cd-equipment-chain/v1'
RECORD = 'catalog.gear.corporate-download'
MP, SID, SHA = (SOURCE_IDENTITY[k] for k in ('manifest', 'id', 'sha256'))
CHAIN = ('equipment_original_field_correction_2026_11_29',
         'smartcar_original_reference_correction_2026_11_29')
SCOPE = ('Shadowrun Third Edition (FASA 1999), including original printed references '
         'to earlier editions; successor equivalence not adjudicated here.')


def read_pair(raw, pos, confirmed):
    require(type(pos) is int and pos in (0, 1), 'cd_equipment_revision_index')
    prefix = 'journal/' if pos else 'journal-gear/'
    names = PRE + (('input-manifest.yml',) if pos else ())
    if confirmed:
        names += (('confirm.json', 'readbacks.json', 'indexed-manifest.yml', 'indexed-verify-source.json') if pos else
                  ('confirmation.json', 'index-readback.json', 'indexed-manifest.yml'))
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        expected = {prefix + n for n in names} | ({prefix} if pos else set())
        entries = z.infolist()
        require(len(entries) == len(expected) and {x.filename for x in entries} == expected and
                sum(x.file_size for x in entries) <= 32 * 1024 * 1024 and
                all((x.is_dir() and stat.S_IFMT(x.external_attr >> 16) in (0, stat.S_IFDIR)) if x.filename == prefix else
                    (not x.is_dir() and stat.S_IFMT(x.external_attr >> 16) in (0, stat.S_IFREG)) for x in entries),
                'cd_equipment_original_archive_members')
        return {n: z.read(prefix + n) for n in names}


def registrations(doc):
    found = {}
    def walk(node, pointer, ancestors):
        if not isinstance(node, (dict, list)):
            return
        require(id(node) not in ancestors, 'cd_equipment_cyclic_manifest')
        ancestors = ancestors | {id(node)}
        if isinstance(node, dict):
            if any(node.get(k) == RECORD for k in ('record', 'id', 'record_id')) or any(node.get(k) == PATH for k in ('path', 'record_path')):
                require(len(pointer) == 1 and pointer[0] in CHAIN and node.get('record') == RECORD and node.get('path') == PATH,
                        'cd_equipment_unexpected_registration')
                found[pointer[0]] = node
            children = node.items()
        else:
            children = enumerate(node)
        for key, value in children:
            walk(value, pointer + (key,), ancestors)
    walk(doc, (), frozenset())
    return found


def transition(before, after, live, pos):
    key = CHAIN[pos]
    require(set(registrations(before)) == set(CHAIN[:pos]) and set(registrations(after)) == set(CHAIN[:pos+1]) and
            set(registrations(live)) == set(CHAIN), 'cd_equipment_registration_set')
    require(key not in before and exact(before, {k:v for k,v in after.items() if k != key}) and
            all(exact(after[k], live[k]) for k in CHAIN[:pos+1]), 'cd_equipment_not_immutable_append')


def verify_chain(git, source, revisions, parse, artifact):
    require(all(type(source.get(k)) is type(v) and source.get(k) == v for k,v in SOURCE_IDENTITY.items()), 'cd_equipment_source_identity')
    require(isinstance(revisions, list) and len(revisions) == 2, 'cd_equipment_two_original_revisions_required')
    require(git.run('rev-parse', '--is-shallow-repository').strip() == b'false', 'cd_equipment_full_history_required')
    live = parse(git.read(MP)); history = []
    for pos, rev in enumerate(revisions):
        key = CHAIN[pos]
        require(set(rev) == {'registration_key', 'prewrite_archive', 'confirmed_archive'} and rev['registration_key'] == key, 'cd_equipment_revision_order')
        pre, post = artifact(rev['prewrite_archive']), artifact(rev['confirmed_archive'])
        a, b = read_pair(pre, pos, False), read_pair(post, pos, True)
        require(all(a[n] == b[n] for n in a), 'cd_equipment_prewrite_changed')
        raw, baseline, snap = a['candidate.yml'], a['baseline.yml'], b['indexed-manifest.yml']
        record, review, plan = parse(raw), load_json(a['source-review.json']), load_json(a['plan.json'])
        confirm = load_json(b['confirm.json' if pos else 'confirmation.json'])
        receipt = load_json(b['readbacks.json' if pos else 'index-readback.json'])
        sem = confirm['commit_sha']; idx = receipt['index']['commit'] if pos else receipt['index_commit']
        expected_record = {'id':RECORD, 'source':SID, 'edition_scope':SCOPE, 'content_class':['equipment_stat'], 'printed_pages':'127-132', 'pdf_pages':'133-138'}
        require(all(exact(record.get(k), v) for k,v in expected_record.items()), 'cd_equipment_record_identity')
        pins = {'protocol':'sr3-gate/v1', 'status':'preflighted', 'record_id':RECORD, 'path':PATH, 'source':SID, 'pdf_sha256':SHA,
                'printed_pages':'127-132', 'pdf_pages':'133-138', 'candidate_sha256':sha(raw), 'expected_blob_sha':blob(raw)}
        require(all(exact(plan.get(k),v) for k,v in pins.items()) and exact(confirm,{**plan,'status':'verified','commit_sha':sem,'readback_blob_sha':blob(raw)}), 'cd_equipment_original_gate_receipt')
        expected_receipt = ({'semantic':{'commit':sem,'blob':blob(raw),'bytes':len(raw),'commit_and_main_exact_match':True},
                             'index':{'commit':idx,'blob':blob(snap),'bytes':len(snap),'commit_and_main_exact_match':True}} if pos else
                            {'semantic_commit':sem,'semantic_blob':blob(raw),'semantic_readback_bytes':len(raw),'index_commit':idx,'index_blob':blob(snap),
                             'index_readback_bytes':len(snap),'actual_readback_exact':True,'index_sha256':sha(snap)})
        require(exact(receipt, expected_receipt), 'cd_equipment_original_index_receipt')
        git.changed(PATH,sem); git.changed(MP,idx); sp,ip = parent(git,sem),parent(git,idx)
        require(ip == sem, 'cd_equipment_index_parent'); git.ancestor(idx,git.head)
        require(git.read(PATH,sem) == git.read(PATH,idx) == raw and git.read(MP,idx) == snap, 'cd_equipment_original_git_bytes')
        before,after = parse(git.read(MP,ip)),parse(snap); transition(before,after,live,pos)
        for doc in (before,after,live):
            require(all(exact(doc.get(k),v) for k,v in {'id':SID,'catalog_number':'FASA7125','publisher':'FASA','edition':'SR3','source_pdf_sha256':SHA,'physical_pdf_pages':151}.items()), 'cd_equipment_manifest_identity')
        prior,inp = blob(git.read(PATH,sp)),blob(git.read(MP,sp)); entry = after[key]
        expected = {'source':SID,'source_pdf_sha256':SHA,'exact_verified_input_manifest_blob':inp,'actual_verify_source':'source_pdf_hash_verified',
                    'record':RECORD,'path':PATH,'printed':[127] if pos else [127,132],'pdf':[133] if pos else [133,138],
                    'prior_blob':prior,'semantic_commit':sem,'semantic_blob':blob(raw),'candidate_sha256':sha(raw),
                    'immutable_sha256':plan['immutable_sha256'],'prewrite_archive_sha256':sha(pre),'confirmation':'verified','new_global_contiguous_pages':0}
        group_key = 'corrected_reference_bindings' if pos else 'corrected_mechanical_groups'
        groups = (['anti_theft','panicbutton','tracking_device','lone_star_response'] if pos else
                  ['smartcar_optional_sota_and_activation','quick_coder_memory_options_skill_and_days','fictional_exposure_tn_duration','hachiman_armor_economy_and_setup'])
        require(set(entry) == set(expected) | {group_key,'disposition'} and all(exact(entry[k],v) for k,v in expected.items()) and
                exact(entry[group_key],groups) and isinstance(entry['disposition'],str) and bool(entry['disposition'].strip()), 'cd_equipment_registration_pins')
        require(review['source'] == SID, 'cd_equipment_review_source')
        if pos:
            require(a['input-manifest.yml'] == git.read(MP,sp) and review['original_sha256'] == SHA and review['live_input_manifest'] == inp and
                    review['previous_record_blob'] == prior and exact(review['printed_page'],127) and exact(review['physical_pdf_page'],133), 'cd_equipment_successor_review_pins')
            require(exact(load_json(b['indexed-verify-source.json']), {'page_images_review':'still_required_independently','sha256':SHA,'source':SID,'status':'source_pdf_hash_verified'}), 'cd_equipment_index_source_receipt')
            prev = history[-1]; git.ancestor(prev['index_commit'],sp)
            require(prior == prev['semantic_blob'] and not git.run('rev-list','--full-history',prev['semantic_commit']+'..'+sp,'--',PATH).strip(), 'cd_equipment_predecessor_link')
        else:
            require(review['source_sha256'] == SHA and review['input_manifest_blob'] == inp and review['prior_blob'] == prior and
                    review['source_verification'] == 'source_pdf_hash_verified' and exact(review['actual_pdf_pages_reviewed'],list(range(133,139))) and
                    exact(review['printed_folios'],list(range(127,133))), 'cd_equipment_first_review_pins')
        with tempfile.TemporaryDirectory() as d:
            t = Path(d)
            for n in ('ingestion_gate.py','connector_preflight.py'):
                (t/n).write_bytes(git.read('tools/ingestion/'+n))
            for n in ('baseline.yml','candidate.yml','plan.json'):
                (t/n).write_bytes(a[n])
            def call(*args):
                return load_json(subprocess.check_output([sys.executable,str(t/'ingestion_gate.py'),*map(str,args)]))
            require(exact(call('prepare',t/'baseline.yml',t/'candidate.yml',PATH,SID,SHA),plan) and
                    exact(call('confirm',t/'plan.json',t/'candidate.yml',sem,blob(raw)),confirm), 'cd_equipment_gate_recheck')
        history.append(dict(registration_key=key,semantic_commit=sem,semantic_blob=blob(raw),semantic_parent=sp,index_commit=idx,index_blob=blob(snap),index_parent=ip,
                            baseline_sha256=sha(baseline),candidate_sha256=sha(raw),immutable_sha256=plan['immutable_sha256'],prewrite_sha256=sha(pre),confirmed_sha256=sha(post),original_review_sha256=sha(a['source-review.json'])))
    require(git.read(PATH) == raw and not git.run('rev-list','--full-history',sem+'..'+git.head,'--',PATH).strip(), 'cd_equipment_current_record_changed')
    return record, {'status':'consistent_original_equipment_chain_bytes','layout':LAYOUT,'revisions':history,'present_day_prepare_rechecked':True,'present_day_confirm_rechecked':True,'formal_acceptance':False,'global_pages_advanced':0}


def attest(att, history, inventory_reviewer, custodian):
    expected = {'protocol':'sr3-cd-equipment-chain-review/v1','source':SID,'source_sha256':SHA,'edition':'SR3','catalog':'FASA7125','publisher':'FASA',
                'path':PATH,'record_id':RECORD,'revisions':history,'baseline_reviewed_independently':True,'candidate_reviewed_independently':True,
                'nested_text_reviewed':True,'historical_custody_and_chronology_reviewed':True,'all_changed_fields_reviewed':True,
                'original_edition_references_preserved':True,'current_source_local_version_controls':True}
    require(all(exact(att.get(k),v) for k,v in expected.items()) and isinstance(att.get('reviewer'),str) and att['reviewer'].strip() and
            att['reviewer'] not in (inventory_reviewer,custodian) and isinstance(att.get('original_review_locator'),str) and att['original_review_locator'].strip(),
            'cd_equipment_independent_custody_required')


def bind_chain(git, source, path, transaction, inventory_reviewer, custodian, parse, artifact):
    require(path == PATH and transaction.get('layout') == LAYOUT and 'independent_attestation' in transaction, 'cd_equipment_independent_custody_required')
    att = load_json(artifact(transaction['independent_attestation']))
    record, diagnostic = verify_chain(git,source,transaction['revisions'],parse,artifact)
    attest(att,diagnostic['revisions'],inventory_reviewer,custodian)
    diagnostic['status'] = 'consistent_independently_bound_equipment_chain'
    return record, diagnostic
