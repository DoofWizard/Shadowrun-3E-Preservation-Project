"""Original R3 Revised PDF208 mechanical inventory and narrow core reference."""
import json
from r3r_remote_sheet import SOURCE

LABEL = 'unnumbered Vehicle Record Sheet after printed p205'
RELATION = 'r3r_vehicle_sheet_damage_modifiers_reference'
PATH = 'rules/vehicles/sr3-core-impact-crash-numeric-p147-148.yml'
RECORD = 'rule.vehicles.sr3-core-impact-crash-numeric-p147-148'
POINTER = '/data/damage_modifiers'
OBLIGATION = 'obligation.' + RECORD + '.damage_modifiers'
CORE_ROWS = [dict(level=level, test_target_number_modifier=tn, initiative_penalty=init,
                  speed_rating_reduction_percent=speed)
             for level, tn, init, speed in [('Light', 1, -1, 0), ('Moderate', 2, -2, 25),
                                           ('Serious', 3, -3, 50)]]
MODIFIERS = [dict(row, speed_rating_reduction_percent=('NA' if i == 0 else row['speed_rating_reduction_percent']))
             for i, row in enumerate(CORE_ROWS)]
GROUPS = {
    'Maintenance Cost': {'cost_operand': 'Total Cost', 'cost_divisor': 100,
                         'stress_operand': 'Stress', 'stress_multiplier': 10},
    'Optempo Cost': {'numerator': 'Maintenance Cost', 'divisor': 100000},
    'Vehicle Condition Monitor Thresholds': {'boxes': 10, 'light': 1, 'moderate': 3, 'serious': 6, 'destroyed': 10},
    'Vehicle Condition Monitor Modifiers': MODIFIERS,
    'Vehicle Condition Monitor Destroyed': 'Crash Test',
}


def typed(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def page_identity(source, page):
    return (all(type(source.get(k)) is type(v) and source.get(k) == v for k, v in SOURCE.items())
            and type(page.get('pdf')) is int and page['pdf'] == 208
            and 'printed' in page and page['printed'] is None
            and page.get('unnumbered_label') == LABEL and page.get('heading') == 'Vehicle Record Sheet'
            and page.get('disposition') == 'mechanical'
            and isinstance(page.get('image_review'), str) and bool(page['image_review'].strip()))


def inventory(source, page):
    """All populated game references, not blank form layout or inferred rules.

    Only Optempo may be split into its exact operand and divisor, preserving
    the existing contradiction rather than inventing precedence.
    """
    if not page_identity(source, page) or not isinstance(page.get('fields'), list):
        return False
    seen = {}
    for f in page['fields']:
        if not isinstance(f, dict):
            return False
        h = f.get('heading')
        if not isinstance(h, str) or h not in GROUPS or f.get('class') != 'rule_exact':
            return False
        if f.get('kind') not in ('row', 'rule', 'condition'):
            return False
        if f.get('lineage') != ('preserved_variant' if h == 'Optempo Cost' else 'sr3_effective'):
            return False
        seen.setdefault(h, []).append(typed(f.get('value')))
    if set(seen) != set(GROUPS):
        return False
    for h, expected in GROUPS.items():
        if seen[h] == [typed(expected)]:
            continue
        if h == 'Optempo Cost' and sorted(seen[h]) == sorted([typed(expected['numerator']), typed(expected['divisor'])]):
            continue
        return False
    return True


def core_binding(source, page, field, binding):
    return (page_identity(source, page) and field.get('heading') == 'Vehicle Condition Monitor Modifiers'
            and field.get('class') == 'rule_exact' and field.get('kind') in ('row', 'rule')
            and field.get('lineage') == 'sr3_effective' and typed(field.get('value')) == typed(MODIFIERS)
            and binding.get('mode') == 'sr3-accepted-core-equivalence/v1' and binding.get('path') == PATH
            and binding.get('pointer') == POINTER and binding.get('core_obligation') == OBLIGATION)


def core_value_matches(source, page, field, binding, core_id, group, actual, comparison):
    """Explicitly retain worksheet NA, not a literal numeric zero or a new rule."""
    return (core_binding(source, page, field, binding) and core_id == RECORD and group == POINTER
            and typed(actual) == typed(CORE_ROWS) and comparison.get('relation') == RELATION
            and 'source_printed' in comparison and comparison['source_printed'] is None
            and comparison.get('worksheet_reference_only') is True
            and comparison.get('preserve_core_conditions_without_weakening') is True
            and comparison.get('light_speed_reduction_worksheet_literal') == 'NA'
            and type(comparison.get('light_speed_reduction_core_percent')) is int
            and comparison['light_speed_reduction_core_percent'] == 0
            and typed(comparison.get('normalized_worksheet_value')) == typed(MODIFIERS)
            and comparison.get('rule_scope') == 'core_procedure_controls'
            and comparison.get('conditions') == 'core_conditions_preserved'
            and comparison.get('exceptions') == 'core_exceptions_preserved'
            and comparison.get('units') == 'identical'
            and comparison.get('optional_status') == 'core_status_preserved')
