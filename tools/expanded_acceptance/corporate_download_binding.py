"""Bounded legacy field admission for independently reviewed FASA7125 tables.

This selects pointer shapes only. Existing source, typed-value, receipt,
index, successor, and independent review checks remain mandatory.
"""

SOURCE = {
    'id': 'source.fasa-7125', 'catalog': 'FASA7125', 'publisher': 'FASA',
    'edition': 'SR3', 'physical_pages': 151,
    'manifest': 'sources/manifests/CorporateDownload.yml',
    'sha256': '7f21e6e6abe689141514fa13b3c843384634aa5b100ea4edf4be4fda6134b44c',
}
RATINGS = 'rules/corporate/corporate-download-ratings.yml'
EQUIPMENT = 'entities/gear/corporate-download-equipment.yml'
CORPS = 'Ares Aztechnology Cross MCT Novatech Renraku Saeder_Krupp Shiawase Wuxing Yamatetsu'.split()
ATTRIBUTES = 'Intelligence Counter_Intelligence Publicity Efficiency Black_Ops Security Matrix Magic Physical'.split()
ASSETS = 'Aerospace Agriculture Biotech Chemicals Computer_Engineering Computer_Science Consumer_Goods Cybernetics Entertainment Finance Heavy_Industry Military_Technology Mystical_Goods Service Total'.split()
CONTACTS = 'general_information specific_details secret_information highly_sensitive_black_information contacts_specialty fixer_or_mr_johnson works_for_corporation'.split()
FOLIOS = {120: 126, 122: 128, 124: 130, 129: 135, 130: 136, 132: 138}
RATING_POINTERS = {
    120: {f'/megacorporate_attributes/{c}/{a}' for c in CORPS for a in ATTRIBUTES},
    122: {f'/contact_knowledge/{a}' for a in CONTACTS},
    124: {f'/megacorporate_asset_ratings/{c}/{a}' for c in CORPS for a in ASSETS},
}
EQUIPMENT_POINTERS = {
    129: {f'/entities/1/stats/persona/{a}' for a in 'Bod Evasion Masking Sensors'.split()}
         | {f'/entities/1/stats/casing/{a}' for a in 'level Impact Ballistic'.split()},
    130: {f'/entities/1/stats/{a}' for a in 'mpcp hardening active_memory storage_memory io_speed response_increase cost'.split()}
         | {f'/entities/2/versions/rating_{r}/{a}' for r in (3, 4, 5) for a in 'size_mp cost availability street_index'.split()},
    132: {f'/entities/4/stats/{a}' for a in 'handling speed acceleration body_armor signature pilot sensor learning_pool initiative fuel economy_km_per_pf idle_minutes_per_pf setup_breakdown_time cost'.split()},
}


def corporate_download_pointer(binding, field, source, page):
    if not all(isinstance(x, dict) for x in (binding, field, source, page)):
        return False
    if any(type(source.get(k)) is not type(v) or source.get(k) != v for k, v in SOURCE.items()):
        return False
    printed, pdf = page.get('printed'), page.get('pdf')
    pointer = binding.get('pointer')
    if not (type(printed) is int and type(pdf) is int and FOLIOS.get(printed) == pdf
            and isinstance(pointer, str) and binding.get('mode', 'source_local') == 'source_local'
            and field.get('kind') == 'row'):
        return False
    if binding.get('path') == RATINGS and field.get('class') == 'rule_exact':
        return pointer in RATING_POINTERS.get(printed, ())
    if binding.get('path') == EQUIPMENT and field.get('class') == 'equipment_stat':
        return pointer in EQUIPMENT_POINTERS.get(printed, ())
    return False
