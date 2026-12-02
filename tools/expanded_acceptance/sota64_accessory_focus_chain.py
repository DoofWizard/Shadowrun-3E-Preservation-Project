"""Read-only original journal chain diagnostic for FanPro25004 pp39 and 68.

Historical position of a registration is not its live list position. This
checks actual replacement transitions and typed deltas, not custody, a complete
original inventory, or acceptance. Initial predecessor journals are not present.
"""
import io
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from mits_compact_receipt import blob, sha, exact, load, parse, need
from sota64_index_receipts import MANIFEST, SOURCE, PDF_SHA, SENSORS
from index_transition import verify as transition
from inline_index_receipt import verify as inline_verify
from validator import ptr

FOCUS = 'rules/magic/sota64-adept-foci-p68.yml'
IDENTITY = {'id': SOURCE, 'source_pdf_sha256': PDF_SHA, 'catalog_number': 'FanPro25004',
            'publisher': 'FanPro', 'edition': 'SR3', 'physical_pdf_pages': 170}
LEGACY = {SENSORS: 'a6d2ae77494b9321dd67defddc8368d088c06dd8',
          FOCUS: '8870f383a8379558d4a964061d9335be83eff19b'}
# semantic commit, index commit, historical registration position, audit key,
# original prewrite and confirmed archive SHA256, journal/member layout.
HISTORY = {
    SENSORS: (
        ('394a3fc0e1e77aa3790cbbf4a51aff8d83142e26', 'ada9761144a98c4b4813af2e1d54e8c7d3d78d2f', 22,
         'enhanced_sensor_options_reconciliation_2026_11_27',
         '21d640b43a0e62281adf977aa56c7e10ddec9810d65fb8e12a8aaf5aadede1cd',
         'b325c074fde95e204c72166324b2b513363378d5d23963c7134a8d2ba330d488', 'sensor'),
        ('a3dbc93ddd4a9c96753c054b2fa886ea40540622', '8c69b6cd8762ff25f33ac290f5ee8abf254c5abe', 23,
         'armor_hit_condition_reconciliation_2026_12_01',
         'eac4ded4ef34a7b4ca32eba2072f85da9ff67e2b0483b21532c6f2ccd19e1820',
         '979b5be4624f9709c416ee5942aa1a4e2e7c3f981adbf1d79002345168441068', 'armor'),
    ),
    FOCUS: (
        ('dc4a4ed0ca8065b84de8db52f7a1564e98bc5160', 'ace57443e7ab18fdc38ef4c452b2da3115f2db4e', 36,
         'adept_focus_recipient_reconciliation_2026_11_30',
         '98f2cd7b7f67e0dff0a82ae3b749b8c2ab9274343c8d41c40ad6b80e9bfcdd27',
         '5518fb262d2154f3ecc011f709e57100ea10b103a7f57e7755acff8b93c64757', 'focus'),
    ),
}
FIELDS = {
    'sensor': {'/data/enhanced_vehicle_sensors/audio_video_improvement_examples',
               '/data/enhanced_vehicle_sensors/audio_video_improvement_examples_nonexhaustive',
               '/data/enhanced_vehicle_sensors/ordinary_magnification_reference', '/summary'},
    'armor': {'/data/peel_n_stick_armor/degradation_condition'},
    'focus': {'/data/adept_focus/benefit_recipient', '/headline'},
}


def changes(a, b, path=''):
    if isinstance(a, dict) and isinstance(b, dict):
        return {x for k in a.keys() | b.keys() for x in
                (changes(a[k], b[k], path + '/' + k) if k in a and k in b else {path + '/' + k})}
    return set() if exact(a, b) else {path}


def members(raw, digest, names):
    need(sha(raw) == digest, 'accessory_focus_archive_pin')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos = z.infolist()
        need(len(infos) == len(names) and set(z.namelist()) == names,
             'accessory_focus_archive_members')
        need(sum(i.file_size for i in infos) <= 8 * 1024 * 1024 and z.testzip() is None,
             'accessory_focus_archive_integrity')
        need(all((i.filename == 'new-journal/' and i.is_dir() and not i.file_size) or
                 (not i.is_dir() and stat.S_IFMT(i.external_attr >> 16) in (0, stat.S_IFREG))
                 for i in infos), 'accessory_focus_archive_member_type')
        return {n: z.read(n) for n in names}


def layout(kind):
    j = {'sensor': 'new-journal/', 'armor': 'armor/journal/', 'focus': 'journal/'}[kind]
    pre = {j + n for n in ('baseline.yml', 'candidate.yml', 'plan.json')}
    if kind == 'sensor':
        prior, review, inp = j+'prior-semantic.yml', j+'source-review.txt', j+'verified-source-manifest.yml'
        pre |= {j, prior, review, inp, j+'preflight.log', j+'source-verify.json'}
        confirm, snap, receipt = j+'verified.json', j+'indexed-manifest.yml', j+'index-receipt.json'
        extra = {j+'index-conflict.json', j+'readback-receipt.json'}
    elif kind == 'armor':
        prior, review, inp = 'armor/prior.yml', 'armor/review.json', MANIFEST
        pre |= {prior, review, inp, 'armor/stage.json'}
        confirm, snap, receipt = j+'confirm.json', j+'indexed-manifest.yml', j+'readback-receipt.json'
        extra = {'armor/baseline.yml', 'armor/candidate.yml', j+'indexed-source-verification.json'}
    else:
        prior, review, inp = 'prior.yml', 'review.json', None
        pre |= {prior, review}
        confirm, snap, receipt = 'confirm.json', 'indexed-manifest.yml', 'index-readback.json'
        extra = {'readback.yml'}
    return j, prior, review, inp, confirm, snap, receipt, pre, pre | extra | {confirm, snap, receipt}


def artifact(raw, locator):
    import base64
    return {'original_locator': locator, 'sha256': sha(raw),
            'bytes_base64': base64.b64encode(raw).decode('ascii')}


def verify_history(git, source, path, archives):
    need(isinstance(source, dict) and isinstance(path, str) and path in HISTORY and
         all(exact(source.get(k), v) for k, v in IDENTITY.items()), 'accessory_focus_scope')
    chain = HISTORY[path]
    need(len(archives) == len(chain) * 2, 'accessory_focus_complete_chain_required')
    need(git.run('rev-parse', '--is-shallow-repository').strip() == b'false', 'accessory_focus_full_history_required')
    need(git.run('rev-list', '--full-history', git.head, '--', path).decode().split() ==
         [r[0] for r in reversed(chain)] + [LEGACY[path]], 'accessory_focus_unreviewed_history')
    live = parse(git.read(MANIFEST)); prior_commit = LEGACY[path]; prior = git.read(path, prior_commit)
    prev_index = None; revisions = []
    for i, (sem, idx, n, key, pre_sha, post_sha, kind) in enumerate(chain):
        j, pname, review, inp, c, m, r, pre_names, post_names = layout(kind)
        a = members(archives[2*i], pre_sha, pre_names)
        b = members(archives[2*i+1], post_sha, post_names)
        need(all(a[k] == b[k] for k in pre_names), 'accessory_focus_prewrite_changed')
        base, raw, plan_raw = (a[j+k] for k in ('baseline.yml', 'candidate.yml', 'plan.json'))
        plan, confirm = load(plan_raw), load(b[c]); sb = blob(raw); rid = plan['record_id']
        pp = 68 if path == FOCUS else 39; cls = 'rule_exact' if path == FOCUS else 'equipment_stat'
        need(rid == ('rule.magic.' if path == FOCUS else 'equipment.') + Path(path).stem and
             all(exact(plan.get(k), v) for k,v in {'protocol':'sr3-gate/v1','status':'preflighted','path':path,
                'source':SOURCE,'pdf_sha256':PDF_SHA,'printed_pages':str(pp),'pdf_pages':str(pp+1),
                'expected_blob_sha':sb,'candidate_sha256':sha(raw)}.items()), 'accessory_focus_plan_scope')
        need(exact(confirm, {**plan, 'status':'verified', 'commit_sha':sem, 'readback_blob_sha':sb}), 'accessory_focus_confirm')
        need(a[pname] == prior == git.read(path, sem+'^') and raw == git.read(path, sem), 'accessory_focus_predecessor_or_candidate')
        if kind == 'armor':
            need(base == b['armor/baseline.yml'] and raw == b['armor/candidate.yml'], 'accessory_focus_duplicate_members')
        if kind == 'focus':
            need(raw == b['readback.yml'], 'accessory_focus_readback')
        git.ancestor(prior_commit, sem)
        if prev_index: git.ancestor(prev_index, sem)
        ip = f'/verified_semantic_records/{n}'
        t = transition(git, MANIFEST, idx, ip, (rid,path,sem,sb), parse, ptr, blob)
        parent_raw = git.read(MANIFEST, t['index_parent']); snapshot = b[m]
        need(snapshot == git.read(MANIFEST,idx), 'accessory_focus_index_snapshot')
        before, after = parse(parent_raw), parse(snapshot)
        need(all(all(exact(doc.get(k), v) for k,v in IDENTITY.items()) for doc in (before,after,live)), 'accessory_focus_manifest_scope')
        old, new = ptr(before,ip), ptr(after,ip)
        expected = {'id':rid,'path':path,'range_printed':[pp,pp],'range_pdf':[pp+1,pp+1],
                    'content_class':cls,'commit':sem,'blob':sb,'gate':'verified','contiguous_advance':False}
        need(exact(new,expected) and exact(old,{**expected,'commit':prior_commit,'blob':blob(prior)}) and
             t['prior_same_record_registrations'] == 1, 'accessory_focus_replacement_identity')
        regs = 'verified_semantic_records'
        need(exact([v for k,v in enumerate(before[regs]) if k != n], [v for k,v in enumerate(after[regs]) if k != n]) and
             key not in before and exact({k:v for k,v in before.items() if k != regs},
                                         {k:v for k,v in after.items() if k not in (regs,key)}), 'accessory_focus_unrelated_index_change')
        note = after[key]
        need(exact(note,live[key]) and all(exact(note.get(k),v) for k,v in {'source_pdf_sha256':PDF_SHA,
             'prior_semantic_commit':prior_commit,'prior_semantic_blob':blob(prior),'semantic_commit':sem,'semantic_blob':sb,
             'candidate_sha256':sha(raw),'immutable_sha256':plan['immutable_sha256'],'new_global_contiguous_pages':0}.items()), 'accessory_focus_note_identity')
        need(note.get('prewrite_archive_sha256',note.get('prewrite_journal_sha256')) == pre_sha and
             note.get('exact_verified_input_manifest_blob',note.get('exact_full_manifest_input_blob')) == blob(parent_raw), 'accessory_focus_input_pin')
        if inp: need(a[inp] == parent_raw, 'accessory_focus_input_manifest_bytes')
        delta = changes(parse(prior),parse(raw))
        need(delta == FIELDS[kind] and set(note['corrected_fields']) == {k for k in delta if k.startswith('/data/')}, 'accessory_focus_unreviewed_delta')
        tx = {'confirm':confirm,'index_commit':idx,'historical_index_receipt_artifact':artifact(b[r],r),
              'historical_index_snapshot_artifact':artifact(snapshot,m)}
        index = inline_verify(git, MANIFEST, tx, t)
        with tempfile.TemporaryDirectory() as d:
            q = Path(d)
            for f in ('ingestion_gate.py','connector_preflight.py'):
                (q/f).write_bytes(git.read('tools/ingestion/'+f))
            for f, data in [('baseline.yml',base),('candidate.yml',raw),('plan.json',plan_raw)]: (q/f).write_bytes(data)
            def gate(*args): return load(subprocess.check_output([sys.executable,str(q/'ingestion_gate.py'),*map(str,args)]))
            need(exact(gate('prepare',q/'baseline.yml',q/'candidate.yml',path,SOURCE,PDF_SHA),plan),'accessory_focus_prepare_recheck')
            need(exact(gate('confirm',q/'plan.json',q/'candidate.yml',sem,sb),confirm),'accessory_focus_confirm_recheck')
        revisions.append({'semantic_commit':sem,'semantic_blob':sb,'index_commit':idx,'index_blob':blob(snapshot),
                          'historical_pointer':ip,'prior_commit':prior_commit,'prior_blob':blob(prior),
                          'prewrite_sha256':pre_sha,'confirmed_sha256':post_sha,'review_sha256':sha(a[review]),
                          'changed_fields':sorted(delta),'index_receipt':index,'prepare_rechecked':True,'confirm_rechecked':True})
        prior, prior_commit, prev_index = raw, sem, idx
    matches = [(i,x) for i,x in enumerate(live['verified_semantic_records']) if x.get('path') == path or x.get('id') == rid]
    need(len(matches) == 1 and exact(matches[0][1],new) and prior == git.read(path), 'accessory_focus_current_registration_or_bytes')
    return {'status':'consistent_original_accessory_focus_correction_chain','path':path,'revisions':revisions,
            'live_pointer':f'/verified_semantic_records/{matches[0][0]}','legacy_predecessor_accepted':False,
            'blockers':['initial_predecessor_original_journal_missing','independent_editorial_custody_attestation_required',
                        'full_original_derived_inventory_required'],'formal_acceptance':False,'global_pages_advanced':0}
