"""Exact FanPro10662 pp28–29 replacement-index receipt, not predecessor custody."""
from inline_index_receipt import require, blob, digest, artifact
from r3r_replacement_receipts import SOURCE, SHA, REGS, same

MANIFEST = 'sources/manifests/Rigger3Revised.yml'
PATH = 'rules/vehicles/r3-revised-maintenance-overhead-qualifications-p28-29.yml'
ID = 'rule.vehicles.r3-revised-maintenance-overhead-qualifications-p28-29'
KEY = 'maintenance_overhead_example_correction_2026_11_26'
FIELDS = {'status', 'source', 'record_id', 'semantic_commit', 'semantic_blob',
          'index_commit', 'index_blob', 'manifest_path', 'index_commit_and_live_bytes_match',
          'source_verification_manifest_blob', 'prewrite_journal_library_id', 'global_pages_advanced',
          'blob_sha', 'commit_sha'}


def verify(git, receipt, receipt_raw, snapshot, transaction, transition, parse):
    """Production inline adapter; existing editorial, original and gate checks remain.

    Current replacement can be verified without inventing the predecessor's
    original journal. The actual prior registration and its bytes must match.
    Private archive locators are compared, not hard-coded or published.
    """
    confirm = transaction['confirm']
    need = lambda ok, code: require(ok, 'r3r_maintenance_' + code)
    need(set(receipt) == FIELDS and receipt['status'] == 'indexed' and
         receipt['source'] == SOURCE and receipt['record_id'] == ID and receipt['manifest_path'] == MANIFEST,
         'receipt_scope')
    need(receipt['index_commit_and_live_bytes_match'] is True and
         type(receipt['global_pages_advanced']) is int and receipt['global_pages_advanced'] == 0,
         'readback_or_page_credit')
    need(confirm.get('protocol') == 'sr3-gate/v1' and confirm.get('status') == 'verified' and
         (confirm.get('source'), confirm.get('pdf_sha256'), confirm.get('record_id'), confirm.get('path'),
          confirm.get('printed_pages'), confirm.get('pdf_pages')) == (SOURCE, SHA, ID, PATH, '28-29', '30-31'),
         'confirm_scope')
    sc, sb = confirm['commit_sha'], confirm['readback_blob_sha']
    ic = transaction['index_commit']
    need(transition.get('status') == 'new_or_changed_verified_registration' and transition.get('index_commit') == ic and
         (receipt['semantic_commit'], receipt['semantic_blob'], receipt['index_commit'], receipt['commit_sha'],
          receipt['index_blob'], receipt['blob_sha']) == (sc, sb, ic, ic, blob(snapshot), blob(snapshot)) and
         confirm['expected_blob_sha'] == sb, 'receipt_pins_or_aliases')
    before_raw = git.read(MANIFEST, transition['index_parent'])
    need(blob(before_raw) == receipt['source_verification_manifest_blob'] and snapshot == git.read(MANIFEST, ic),
         'manifest_bytes')
    before, after = parse(before_raw), parse(snapshot)
    identity = {'id':SOURCE, 'source_pdf_sha256':SHA, 'catalog_number':'FanPro10662',
                'edition':'Shadowrun Third Edition', 'publisher':'FanPro'}
    need(all(all(d.get(k) == v for k,v in identity.items()) for d in (before, after)), 'manifest_source')
    need(KEY not in before and KEY in after and same({k:v for k,v in before.items() if k != REGS},
         {k:v for k,v in after.items() if k not in (REGS, KEY)}), 'unrelated_manifest_change')
    old, new = before[REGS], after[REGS]
    match = lambda rows: [i for i,r in enumerate(rows) if r.get('id') == ID or r.get('path') == PATH]
    loc = match(old)
    need(len(old) == len(new) and len(loc) == 1 and match(new) == loc, 'registration_count')
    i = loc[0]
    need(transition['index_pointer'] == f'/{REGS}/{i}' and
         all(same(a,b) for j,(a,b) in enumerate(zip(old,new)) if j != i), 'registration_delta')
    journal = transaction['prewrite_journal_artifact']
    baseline, candidate = artifact(journal['baseline']), artifact(journal['candidate'])
    need(digest(baseline) == transaction['baseline_sha256'] and digest(candidate) == confirm['candidate_sha256'] and
         blob(candidate) == sb and candidate == git.read(PATH, sc) == git.read(PATH), 'journal_bytes')
    common = {'id':ID, 'path':PATH, 'range_printed':[28,29], 'range_pdf':[30,31], 'content_class':'rule_exact',
              'original_source_sha256':SHA, 'gate':'verified', 'contiguous_advance':False}
    expected = {**common, 'commit':sc, 'blob':sb, 'baseline_sha256':digest(baseline),
                'candidate_sha256':digest(candidate), 'immutable_sha256':confirm['immutable_sha256']}
    need(same(new[i], expected) and old[i]['blob'] != sb and
         all(k in old[i] and same(old[i][k], v) for k,v in common.items()), 'registration_identity')
    git.ancestor(old[i]['commit'], sc)
    prior_record = git.read(PATH, old[i]['commit'])
    need(blob(prior_record) == old[i]['blob'] and digest(prior_record) == old[i]['candidate_sha256'], 'predecessor_bytes')
    section = after[KEY]
    locator = receipt['prewrite_journal_library_id']
    need(isinstance(locator,str) and locator.strip(), 'prewrite_locator')
    expected_section = {'prior_verified_registration':old[i], 'current_commit':sc, 'current_blob':sb,
        'source_verification_manifest_blob':blob(before_raw), 'source_pdf_verification':'source_pdf_hash_verified',
        'prewrite_journal_library_id':locator, 'gate':'verified', 'new_record_count':0,
        'global_page_credit':0, 'acceptance':'coverage_only'}
    need(isinstance(section,dict) and set(section) == set(expected_section) | {'correction','outstanding'} and
         all(same(section[k],v) for k,v in expected_section.items()) and
         all(isinstance(section[k],str) and section[k].strip() for k in ('correction','outstanding')), 'preserved_history')
    return {'status':'consistent_original_index_artifacts', 'schema':'r3r-maintenance-replacement-index-receipt/v1',
            'index_commit':ic, 'index_blob':blob(snapshot), 'receipt_sha256':digest(receipt_raw),
            'snapshot_sha256':digest(snapshot), 'receipt_prior_blob':blob(before_raw), 'receipt_prior_blob_checked':True,
            'predecessor_original_custody_certified':False, 'formal_acceptance':False}
