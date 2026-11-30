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
