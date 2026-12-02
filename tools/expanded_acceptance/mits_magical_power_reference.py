"""Exact same-source table-reference relation for one independently reviewed SR3 row.

Only a page-binding relation; the ordinary current transaction, historical
receipt, editorial custody, original inventory and typed-value checks remain.
"""
SOURCE = {'id': 'source.mits', 'catalog': 'FASA7907', 'publisher': 'FASA Corporation',
          'edition': 'SR3', 'physical_pages': 178, 'manifest': 'sources/manifests/MitS.yml',
          'sha256': 'd96829f0393ed61052d7d7b8ab9e355c37156788dd5594ff4bd1e30df6eed427'}
PATH = 'rules/magic/mits-magicians-way-original-p22.yml'
POINTER = '/data/character_creation/magical_power_cost_per_level'
RECORD_ID = 'rule.magic.mits-magicians-way-original'
BLOB = 'a69409a8aca9d1865dbc7c9cd62b0fab47e11860'
PROTOCOL = 'sr3-mits-magical-power-table-reference/v1'


def _exact(actual, expected):
    return type(actual) is type(expected) and actual == expected


def _nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def _page(page, printed, pdf):
    return (_exact(page.get('printed'), printed) and _exact(page.get('pdf'), pdf)
            and page.get('disposition') == 'mechanical' and _nonblank(page.get('image_review')))


def _field(field, heading, kind):
    return (field.get('heading') == heading and field.get('class') == 'rule_exact'
            and field.get('kind') == kind and field.get('lineage') == 'sr3_effective'
            and _exact(field.get('value'), 1))


def _binding(binding):
    return (binding.get('mode', 'source_local') == 'source_local'
            and binding.get('path') == PATH and binding.get('pointer') == POINTER)


def comparison_matches(source, fid, fields, bindings, proof, reviewer, custodian):
    """Structural proof only. Never substitutes for authentic reviewed evidence."""
    try:
        if not all(_exact(source.get(k), v) for k, v in SOURCE.items()):
            return False
        if not (_nonblank(reviewer) and _nonblank(custodian) and reviewer != custodian):
            return False
        field, page = fields[fid]
        binding = bindings[fid]
        target = binding['same_source_reference']
        target_field, target_page = fields[target]
        target_binding = bindings[target]
        if not (_nonblank(target) and fid != target and _page(page, 164, 165)
                and _field(field, 'Physical Adept Powers Table', 'row')
                and _binding(binding) and _page(target_page, 22, 23)
                and _field(target_field, 'Magical Power', 'rule')
                and _binding(target_binding) and 'same_source_reference' not in target_binding):
            return False
        expected = {'protocol': PROTOCOL, 'source_sha256': SOURCE['sha256'],
                    'table_obligation': fid, 'target_obligation': target,
                    'table_printed': 164, 'table_pdf': 165, 'target_printed': 22, 'target_pdf': 23,
                    'row': 'Magical Power', 'cost': 1, 'cost_basis': 'per_level',
                    'record_id': RECORD_ID, 'record_blob': BLOB, 'path': PATH, 'pointer': POINTER,
                    'table_image_review': page['image_review'], 'target_image_review': target_page['image_review'],
                    'reviewer': reviewer, 'custodian': custodian, 'explicit_reference_reviewed': True,
                    'same_cost_and_units_reviewed': True, 'no_distinct_table_mechanics': True}
        return (isinstance(proof, dict) and set(proof) == set(expected)
                and all(_exact(proof[k], v) for k, v in expected.items()))
    except (KeyError, TypeError, AttributeError):
        return False


def record_matches(record, live_blob):
    """Only the exact independently pinned current record, not an older version."""
    try:
        return (live_blob == BLOB and record.get('id') == RECORD_ID
                and record.get('source') == SOURCE['id'] and record.get('edition_scope') == 'SR3'
                and record.get('content_class') == ['rule_exact']
                and record.get('printed_pages') == '22,24' and record.get('pdf_pages') == '23,25'
                and _exact(record['data']['character_creation']['magical_power_cost_per_level'], 1))
    except (KeyError, TypeError, AttributeError):
        return False
