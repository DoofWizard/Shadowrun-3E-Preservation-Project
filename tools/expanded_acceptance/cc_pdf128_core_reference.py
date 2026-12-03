"""Narrow route for two bounded original CC PDF128 reference groups.

This is not a complete sheet inventory or an independent historic attestation.
The literal special/parenthesized rows, conditions, exceptions and conflicting
cell remain separately required. No source-local journal is replaced.
"""
import json
SOURCE = {'id':'source.cc','catalog':'FASA7908','publisher':'FASA Corporation',
          'edition':'SR3','physical_pages':130,'manifest':'sources/manifests/CannonCompanion.yml',
          'sha256':'7b979ed358aaa23bbe68eb95a0887b1315f302bedd6bcc04df00d8d68fbd84a4'}
LABEL = 'unnumbered weapon record sheet following p126'
RELATION = 'cc_pdf128_ordinary_range_reference'
PATH = 'rules/combat/sr3-core-imaging-range-shift-p110-113.yml'
RECORD = 'rule.combat.sr3-core-imaging-range-shift-p110-113'
ROUTES = {
  'Ranged Attack Target Numbers / ordinary column categories': ('range_category_sequence', ['Short','Medium','Long','Extreme']),
  'Ranged Attack Target Numbers / Standard ordinary lookup': ('base_target_number_by_category', {'Short':4,'Medium':5,'Long':6,'Extreme':9}),
}

def typed(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)

def page_identity(source,page):
    return (isinstance(source,dict) and isinstance(page,dict)
        and all(type(source.get(k)) is type(v) and source.get(k)==v for k,v in SOURCE.items())
        and type(page.get('pdf')) is int and page['pdf']==128 and 'printed' in page and page['printed'] is None
        and page.get('unnumbered_label')==LABEL and page.get('heading')=='WEAPON RECORD SHEET'
        and page.get('disposition')=='mechanical' and isinstance(page.get('image_review'),str) and bool(page['image_review'].strip()))

def core_binding(source,page,field,binding):
    if not page_identity(source,page) or not isinstance(field,dict) or not isinstance(binding,dict): return False
    route=ROUTES.get(field.get('heading')) if isinstance(field.get('heading'),str) else None
    if not route: return False
    key,value=route
    return (field.get('class')=='rule_exact' and field.get('kind')=='row' and field.get('lineage')=='sr3_effective'
        and typed(field.get('value'))==typed(value) and binding.get('mode')=='sr3-accepted-core-equivalence/v1'
        and binding.get('path')==PATH and binding.get('pointer')=='/data/'+key
        and binding.get('core_obligation')=='obligation.'+RECORD+'.'+key)

def core_value_matches(source,page,field,binding,core_id,group,actual,comparison):
    if not core_binding(source,page,field,binding): return False
    return (core_id==RECORD and group==binding['pointer'] and typed(actual)==typed(field['value'])
        and comparison.get('relation')==RELATION and 'source_printed' in comparison and comparison['source_printed'] is None
        and comparison.get('worksheet_reference_only') is True
        and comparison.get('ordinary_nonparenthesized_only') is True
        and comparison.get('alternate_values_and_footnotes_separately_required') is True
        and comparison.get('preserve_core_conditions_without_weakening') is True
        and comparison.get('rule_scope')=='core_procedure_controls'
        and comparison.get('conditions')=='core_conditions_preserved'
        and comparison.get('exceptions')=='core_exceptions_preserved'
        and comparison.get('units')=='identical' and comparison.get('optional_status')=='core_status_preserved')
