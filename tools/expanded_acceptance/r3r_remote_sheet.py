"""Narrow review/binding contract for the unnumbered R3 Revised PDF209.

This is an acceptance-only adapter for printed game reference values. It does
not assign a printed folio, change source precedence, or attest custody. The
signal monitor remains a separate source-local obligation.
"""
import json

SOURCE = {'id': 'source.fanpro-10662', 'catalog': 'FanPro10662',
          'publisher': 'FanPro', 'edition': 'SR3', 'physical_pages': 210,
          'manifest': 'sources/manifests/Rigger3Revised.yml',
          'sha256': '88c3670ad4f39efebb1ee0545c222e4153bc4a5e1114e138e063e4f845a36909'}
LABEL = 'unnumbered Remote Control Record Sheet'
HEADING = 'Remote Control Record Sheet'
RELATION = 'r3r_remote_sheet_reference'
MODE = 'sr3-accepted-core-equivalence/v1'
FLUX_PATH = 'rules/vehicles/sr3-core-flux-range-modifiers-p136-137.yml'
DRONE_PATH = 'rules/drones/sr3-core-remote-deck-subscriber-limits-p156.yml'
FLUX_GROUP = '/data/original_mechanics'
DRONE_GROUP = '/data/subscriber_list'
FLUX_ID = 'rule.vehicles.sr3-core-flux-range-modifiers-p136-137'
DRONE_ID = 'rule.drones.sr3-core-remote-deck-subscriber-limits-p156'
# Source-derived normalized worksheet values, not an automatic parser of prose.
FLUX = [{'flux': i, 'range_m': v} for i,v in enumerate(
    (250,1000,2000,4000,6000,9000,12000,16000,20000,25000))] + [
    {'flux': '10+', 'range_km': '2 x Flux Rating + 10'}]
GROUPS = {
    'Flux Ranges': (FLUX_PATH, FLUX_ID, FLUX_GROUP, FLUX_GROUP+'/flux_to_range', FLUX, FLUX),
    'Maximum Active': (DRONE_PATH, DRONE_ID, DRONE_GROUP, DRONE_GROUP+'/active_control_limit',
                       {'deck_rating_multiplier': 1}, 'The deck can actively control only as many drones as its Rating.'),
    'Maximum Subscribed': (DRONE_PATH, DRONE_ID, DRONE_GROUP, DRONE_GROUP+'/capacity_formula',
                           {'deck_rating_multiplier': 2}, 'Subscriber list holds a number of drones equal to twice the remote-control deck Rating.'),
}
MONITOR_HEADING = 'Signal Condition Monitor'
MONITOR = {'channels': ['command', 'simsense', 'system'], 'boxes': 10,
           'thresholds': {'light': 1, 'moderate': 3, 'serious': 6, 'disengaged': 10},
           'tn_modifiers': {'light': 1, 'moderate': 2, 'serious': 3}}


def typed(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def location(source, page):
    return (all(type(source.get(k)) is type(v) and source.get(k) == v for k,v in SOURCE.items())
            and type(page.get('pdf')) is int and page['pdf'] == 209)


def page_identity(source, page):
    return (location(source, page) and 'printed' in page and page['printed'] is None
            and page.get('unnumbered_label') == LABEL and page.get('heading') == HEADING
            and page.get('disposition') == 'mechanical'
            and isinstance(page.get('image_review'), str) and bool(page['image_review'].strip()))


def inventory(source, page):
    """Require the three core reference groups AND the separate monitor group.

    The page inventory is bounded to the populated mechanical references;
    blank tracking boxes and headings are not numeric rules. The monitor may
    not be silently omitted just to make the core bindings pass.
    """
    if not page_identity(source, page) or not isinstance(page.get('fields'), list):
        return False
    fields = page['fields']
    if len(fields) != 4 or not all(isinstance(f, dict) for f in fields):
        return False
    groups = {f.get('heading'): f for f in fields}
    if set(groups) != set(GROUPS) | {MONITOR_HEADING}:
        return False
    for heading, f in groups.items():
        value = GROUPS[heading][4] if heading in GROUPS else MONITOR
        if (f.get('class') != 'rule_exact' or f.get('kind') not in ('rule', 'row')
                or f.get('lineage') != 'sr3_effective' or typed(f.get('value')) != typed(value)):
            return False
    return True


def core_binding(source, page, field, binding):
    if not page_identity(source, page) or field.get('heading') not in GROUPS:
        return False
    path, rid, group, pointer, value, _ = GROUPS[field['heading']]
    return (field.get('class') == 'rule_exact' and field.get('kind') in ('row','rule')
            and field.get('lineage') == 'sr3_effective' and typed(field.get('value')) == typed(value)
            and binding.get('mode') == MODE and binding.get('path') == path
            and binding.get('pointer') == pointer
            and binding.get('core_obligation') == 'obligation.'+rid+'.'+group.split('/')[-1])


def core_value_matches(source, page, field, binding, core_id, group, actual, comparison):
    if not core_binding(source, page, field, binding):
        return False
    _, expected_id, expected_group, _, value, core_value = GROUPS[field['heading']]
    return (core_id == expected_id and group == expected_group and typed(actual) == typed(core_value)
            and 'source_printed' in comparison and comparison['source_printed'] is None
            and comparison.get('relation') == RELATION
            and comparison.get('worksheet_reference_only') is True
            and comparison.get('preserve_core_conditions_without_weakening') is True
            and comparison.get('normalized_worksheet_value') is not None
            and typed(comparison['normalized_worksheet_value']) == typed(value)
            and comparison.get('rule_scope') == 'core_procedure_controls'
            and comparison.get('conditions') == 'core_conditions_preserved'
            and comparison.get('exceptions') == 'core_exceptions_preserved'
            and comparison.get('units') == 'identical'
            and comparison.get('optional_status') == 'core_status_preserved')

# The original p38 diagram and the unnumbered PDF209 reproduce the same
# monitor. The revised source's independently indexed p38 record stores the
# thresholds and explicitly retains the other values from a pinned legacy
# record. Bind that exact composite, never promote the legacy record itself
# to an accepted SR3 transaction or create a fictitious second publication.
MONITOR_PATH = 'rules/rigging/r3-revised-signal-monitor-thresholds-p38.yml'
MONITOR_ID = 'rule.rigging.r3-revised-signal-monitor-thresholds-p38'
MONITOR_BLOB = '03d96573528f0218f302ea8d05a6c840c584d130'
MONITOR_BASE_PATH = 'rules/rigging/signal-condition-monitor.yml'
MONITOR_BASE_BLOB = '72f2fa5a1ce39b6a6d8be03b20ceadea9cbbe3d5'
MONITOR_SCOPE = 'FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG'
MONITOR_POINTER = '/data/monitor'
MONITOR_RELATION = 'r3r_pdf209_p38_monitor_reference'
MONITOR_RETAINED = ['10 boxes per channel', '1 box per net success',
                    '+1/+2/+3 TN modifiers', 'disengaged at 10 boxes']


def monitor_binding(source, page, field, binding):
    return (page_identity(source, page) and field.get('heading') == MONITOR_HEADING
            and field.get('class') == 'rule_exact' and field.get('kind') in ('row', 'rule')
            and field.get('lineage') == 'sr3_effective' and typed(field.get('value')) == typed(MONITOR)
            and binding.get('mode', 'source_local') == 'source_local'
            and binding.get('path') == MONITOR_PATH and binding.get('pointer') == MONITOR_POINTER
            and binding.get('relation') == MONITOR_RELATION)


def monitor_record(source, path, record):
    if not location(source, {'pdf': 209}) or path != MONITOR_PATH:
        return False
    data = record.get('data', {})
    return (record.get('id') == MONITOR_ID and record.get('source') == source['id']
            and record.get('edition_scope') == MONITOR_SCOPE
            and record.get('printed_pages') == '38' and record.get('pdf_pages') == '40'
            and record.get('content_class') == ['rule_exact']
            and data.get('provenance') == {'publication': 'Rigger 3 Revised', 'publisher': 'FanPro',
                'catalog_number': 'FanPro10662', 'edition': 'Shadowrun Third Edition',
                'source_pdf_sha256': source['sha256']}
            and typed(data.get('monitor')) == typed({'thresholds_in_filled_boxes': {
                'light': 1, 'moderate': 3, 'serious': 6}, 'applies_to_channels': MONITOR['channels']})
            and data.get('reuse', {}).get('path') == MONITOR_BASE_PATH
            and data.get('reuse', {}).get('blob') == MONITOR_BASE_BLOB
            and data.get('reuse', {}).get('retained_fields') == MONITOR_RETAINED)


def monitor_comparison(source, field, proof, reviewer, custodian):
    """Require a separate source-page comparison, not an invented folio or a receipt."""
    return (isinstance(proof, dict) and proof.get('relation') == MONITOR_RELATION
            and proof.get('source_id') == source['id'] and proof.get('source_sha256') == source['sha256']
            and proof.get('source_field_id') == field['id']
            and 'worksheet_printed' in proof and proof['worksheet_printed'] is None
            and type(proof.get('worksheet_pdf')) is int and proof['worksheet_pdf'] == 209
            and type(proof.get('target_printed')) is int and proof['target_printed'] == 38
            and type(proof.get('target_pdf')) is int and proof['target_pdf'] == 40
            and proof.get('target_path') == MONITOR_PATH and proof.get('target_blob') == MONITOR_BLOB
            and proof.get('retained_base_path') == MONITOR_BASE_PATH and proof.get('retained_base_blob') == MONITOR_BASE_BLOB
            and typed(proof.get('normalized_worksheet_value')) == typed(MONITOR)
            and proof.get('all_diagram_fields_compared') is True
            and proof.get('preserve_p38_conditions_and_legacy_scope') is True
            and proof.get('legacy_record_is_not_formally_accepted_by_this_binding') is True
            and isinstance(reviewer, str) and bool(reviewer.strip()) and reviewer != custodian
            and proof.get('reviewer') == reviewer
            and all(isinstance(proof.get(k), str) and proof[k].strip() for k in ('worksheet_image_review', 'p38_image_review')))


def monitor_value_matches(git, source, page, field, binding, record, proof, reviewer, custodian):
    """Called only *after* the existing source-local record/receipt/index checks.

    The normalized composite is deliberately fixed to this exact verified
    p38 record and explicit pinned reuse; no general prose normalization.
    Independent custody and the original historical archive are still required.
    """
    from core_equivalence import git_blob
    if not (monitor_binding(source, page, field, binding)
            and monitor_record(source, binding['path'], record)
            and monitor_comparison(source, field, proof, reviewer, custodian)):
        return False
    import yaml
    raw = git.read(MONITOR_PATH)
    return (git_blob(raw) == MONITOR_BLOB and typed(yaml.safe_load(raw)) == typed(record)
            and git_blob(git.read(MONITOR_BASE_PATH)) == MONITOR_BASE_BLOB)
