"""Fail-closed handling of five repeated folios in the enrolled FASA7125 PDF.

A duplicate physical scan is not a zero-rule page or new rule obligation.
The independent inventory must explicitly reconcile it to its primary page.
Only the exact authenticated source is eligible; alternate scans still
require an independent content-equivalence review, not a raster heuristic.
"""
import hashlib

from corporate_download_binding import SOURCE

# duplicate physical PDF page: (printed folio, primary physical page, pixel-identical)
PAIRS = {8: (5, 6, True), 22: (19, 21, False), 35: (31, 34, False),
         44: (39, 43, False), 47: (41, 46, True)}


def applies(source):
    return isinstance(source, dict) and all(type(source.get(k)) is type(v)
            and source.get(k) == v for k, v in SOURCE.items())


def require(ok, code):
    if not ok:
        raise ValueError(code)


def render_pins(doc):
    """Hash actual RGB raster dimensions and pixels, at fixed 108 dpi."""
    import fitz
    require(len(doc) == SOURCE['physical_pages'], 'cd_duplicate_pdf_count')
    pins = {}
    for n in sorted(set(PAIRS) | {v[1] for v in PAIRS.values()}):
        pix = doc[n-1].get_pixmap(matrix=fitz.Matrix(1.5, 1.5),
                                  colorspace=fitz.csRGB, alpha=False)
        header = f'{pix.width}x{pix.height}x{pix.n}\0'.encode('ascii')
        pins[n] = hashlib.sha256(header + pix.samples).hexdigest()
    return pins


def validate(source, pages, pins=None, *, structural_only=False):
    """Return only explicitly reconciled duplicate physical pages.

    The production validator supplies actual pins after verify-source. Triage
    may check structural prerequisites without claiming original verification.
    Every primary page remains subject to ordinary full inventory/field gates.
    """
    duplicates = [p for p in pages if isinstance(p, dict)
                  and p.get('disposition') == 'duplicate_scan']
    if not applies(source):
        require(not duplicates, 'cd_duplicate_wrong_source')
        return set()
    require(isinstance(pages, list), 'cd_duplicate_page_inventory')
    indexed = {p['pdf']: p for p in pages if isinstance(p, dict)
               and type(p.get('pdf')) is int}
    require(len(indexed) == len(pages), 'cd_duplicate_page_inventory')
    require({p.get('pdf') for p in duplicates} == set(PAIRS),
            'cd_duplicate_physical_inventory_incomplete')
    for n, (folio, original, identical) in PAIRS.items():
        p, primary = indexed.get(n, {}), indexed.get(original, {})
        require(type(p.get('printed')) is int and p['printed'] == folio
                and type(primary.get('printed')) is int and primary['printed'] == folio,
                'cd_duplicate_wrong_folio_mapping')
        require(p.get('fields') == [] and p.get('no_page_credit') is True
                and isinstance(p.get('reason'), str) and p['reason'].strip()
                and p.get('image_review') and p.get('heading')
                and primary.get('image_review') and primary.get('heading'),
                'cd_duplicate_review_or_no_credit_missing')
        require(primary.get('disposition') in ('mechanical', 'zero_rules')
                and isinstance(primary.get('fields'), list), 'cd_duplicate_primary_unreviewed')
        fields = primary['fields']
        ids = [f.get('id') for f in fields if isinstance(f, dict)]
        require(len(ids) == len(fields) and all(isinstance(i, str) and i for i in ids)
                and len(set(ids)) == len(ids)
                and bool(ids) == (primary['disposition'] == 'mechanical'),
                'cd_duplicate_primary_fields_invalid')
        proof = p.get('duplicate_review')
        require(isinstance(proof, dict) and set(proof) == {
            'primary_pdf', 'same_printed_content_reviewed', 'distinct_mechanics_absent',
            'primary_field_ids', 'primary_pixel_sha256', 'duplicate_pixel_sha256', 'review_basis'},
            'cd_duplicate_proof_shape')
        require(type(proof['primary_pdf']) is int and proof['primary_pdf'] == original
                and proof['same_printed_content_reviewed'] is True
                and proof['distinct_mechanics_absent'] is True
                and isinstance(proof['primary_field_ids'], list)
                and proof['primary_field_ids'] == ids
                and isinstance(proof['review_basis'], str) and proof['review_basis'].strip(),
                'cd_duplicate_independent_content_review_required')
        a, b = proof['primary_pixel_sha256'], proof['duplicate_pixel_sha256']
        require(all(isinstance(h, str) and len(h) == 64 and all(c in '0123456789abcdef' for c in h)
                    for h in (a, b)) and (a == b) == identical, 'cd_duplicate_pixel_identity')
        if not structural_only:
            require(isinstance(pins, dict) and pins.get(original) == a and pins.get(n) == b,
                    'cd_duplicate_actual_pixel_pins_required')
    return set(PAIRS)
