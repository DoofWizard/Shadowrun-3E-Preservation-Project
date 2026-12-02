"""Exact archived historical SOTA2064 index receipts; never source acceptance.

Only the three independently reconciled historical versions are recognized.
The caller must use the actual historical Git view and separately verify the
original prewrite/confirm journals, source review and independent custody.
"""
from inline_index_receipt import blob, digest, require
from sota64_correction_receipts import MOTION, SNITCH, SCOPES
from sota64_index_receipts import SOURCE, PDF_SHA, MANIFEST, folios
from r3r_recent_index_receipts import typed

# semantic commit -> (path, semantic blob, index commit, index blob,
# original index receipt SHA256, original immutable SHA256)
PINS = {
    'bc4d002579379dad237b6bf423964e829badb732': (
        MOTION, '2724886fbd8d01c380885aa4e3b7b5f504ba1027',
        '3d34b7eb28cea8f033b49479b06b2a1fe854d3e9', '0276be1eb424d2352c2572b473413f66766e3cbc',
        '96a40251da4449994dba07d0ca7d9e07cbf54c5a69a56e1223dd53eac27014dd', 'e24dcfd8f7bba8532527ef832589affdfc7f829dece9a1494dc36f6ac8b69484'),
    'c0080f19ddda01f3aac89b96942657288ddc3927': (
        MOTION, '50707900371a38bc3ee7adb831e66722267629ce',
        '78bb6089a25fcb009270e126c536b1f27c34cb47', '06c85c7667db1d5686a294273f3f34914660e012',
        '4357902efe165e8a18926626aa27b1e7ab60bf31b113b934bf34319d17b63347', 'fe8b0863e8d17219f7f8fb8d0b8f3f38aa0d1280c9d4170d5df1cbc7987028a5'),
    '84e86e64ee917c28f6b9f7a94d8e4107a99d3421': (
        SNITCH, 'bb386f168e0f39c8bc0d11df237b312630512af4',
        '2f5291cf553215c2e6156d0986420d5de77d922a', '7ee720178ef1f8e92cca35644a893ed2f048dcab',
        '896da3307bd9b0d01e61e81c540c357d6fda8cf4d4cf619c6897231c482410af', '004cf966863544ae649b9d06e8ad245e23a7efcc083a1fddff989c5126f162d0'),
}


def applies(confirm):
    return isinstance(confirm, dict) and isinstance(confirm.get('commit_sha'), str) and confirm['commit_sha'] in PINS


def verify(git, receipt_raw, snapshot, transaction, transition, parse, ptr):
    confirm = transaction['confirm']; sc = confirm.get('commit_sha')
    require(applies(confirm), 'sota64_legacy_unknown_commit')
    path, sb, index, ib, rd, immutable = PINS[sc]
    rid, printed, pdf, cls, *_ = SCOPES[path]
    require(digest(receipt_raw) == rd, 'sota64_legacy_original_receipt_digest')
    require(blob(snapshot) == ib and snapshot == git.read(MANIFEST, index) and
            transaction.get('index_commit') == index, 'sota64_legacy_index_snapshot')
    raw = git.read(path, sc)
    require(blob(raw) == sb and raw == git.read(path), 'sota64_legacy_historical_record_view')
    expected = dict(protocol='sr3-gate/v1', status='verified', source=SOURCE, pdf_sha256=PDF_SHA,
                    path=path, record_id=rid, printed_pages=folios(printed), pdf_pages=folios(pdf),
                    commit_sha=sc, readback_blob_sha=sb, expected_blob_sha=sb,
                    candidate_sha256=digest(raw), immutable_sha256=immutable)
    require(typed(confirm, expected), 'sota64_legacy_confirm_identity')
    # The immutable receipt bytes bind the original schema and readback claims.
    # A fresh Git transition independently checks actual single-path history.
    from index_transition import verify as verify_transition
    actual = verify_transition(git, MANIFEST, index, transition['index_pointer'],
                               (rid, path, sc, sb), parse, ptr, blob)
    require(typed(actual, transition) and actual['prior_same_record_registrations'] == 1,
            'sota64_legacy_actual_transition')
    doc = parse(snapshot)
    require(all(typed(doc.get(k), v) for k, v in dict(id=SOURCE, catalog_number='FanPro25004',
            publisher='FanPro', edition='SR3', source_pdf_sha256=PDF_SHA, physical_pdf_pages=170).items()),
            'sota64_legacy_source_identity')
    entry = dict(id=rid, path=path, range_printed=printed, range_pdf=pdf, content_class=cls,
                 commit=sc, blob=sb, gate='verified', contiguous_advance=False)
    require(typed(ptr(doc, actual['index_pointer']), entry), 'sota64_legacy_registration_scope')
    return dict(status='consistent_original_index_artifacts', schema='sota64-pinned-legacy-index-receipt/v1',
                index_commit=index, index_blob=ib, receipt_sha256=rd, snapshot_sha256=digest(snapshot),
                receipt_prior_blob=None, receipt_prior_blob_checked=False,
                predecessor_original_receipt_verified=False, independent_custody_attested_by_adapter=False,
                formal_acceptance=False)
