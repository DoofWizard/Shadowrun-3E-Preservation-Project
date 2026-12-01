"""Narrow acceptance-only adapters for observed source-local binding schemas."""
import re

from source_index_receipts import MM, MM_SOURCE, MM_SHA, require
from target_matrix_binding import target_matrix_table_pointer
from corporate_download_binding import corporate_download_pointer


def safe_git_path(path):
    return isinstance(path, str) and (path == MM or bool(re.fullmatch(
        r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*', path))) and not {'.', '..'}.intersection(path.split('/'))


def mits_elemental_pointer(binding, field, source, page):
    """Admit only original p106/PDF107 elemental game-stat fields, not receipts."""
    identity = {
        'id': 'source.mits', 'catalog': 'FASA7907', 'publisher': 'FASA Corporation',
        'edition': 'SR3', 'physical_pages': 178, 'manifest': 'sources/manifests/MitS.yml',
        'sha256': 'd96829f0393ed61052d7d7b8ab9e355c37156788dd5594ff4bd1e30df6eed427',
    }
    if not all(isinstance(x, dict) for x in (binding, field, source, page)):
        return False
    if any(type(source.get(k)) is not type(v) or source.get(k) != v for k, v in identity.items()):
        return False
    if (type(page.get('printed')) is not int or page['printed'] != 106 or
            type(page.get('pdf')) is not int or page['pdf'] != 107 or
            field.get('class') != 'rule_exact' or
            binding.get('mode', 'source_local') != 'source_local'):
        return False
    paths = {f'entities/spirits/element-{n}.yml': count for n, count in
             [('gnome', 6), ('salamander', 8), ('sylph', 8), ('undine', 8)]}
    path, pointer = binding.get('path'), binding.get('pointer')
    if not isinstance(path, str) or path not in paths or not isinstance(pointer, str):
        return False
    if pointer in ('/intrinsic/domain', '/intrinsic/weakness'):
        return field.get('kind') in ('rule', 'row', 'condition', 'exception')
    if field.get('kind') not in ('rule', 'row'):
        return False
    allowed = ({f'/intrinsic/attributes/{a}' for a in 'B Q S C W I E R'.split()} |
               {'/intrinsic/initiative/physical', '/intrinsic/initiative/astral',
                '/intrinsic/attack', '/intrinsic/powers'} |
               {f'/intrinsic/powers/{i}' for i in range(paths[path])})
    if path == 'entities/spirits/element-gnome.yml':
        allowed.add('/intrinsic/reach_bonus')
    return pointer in allowed



def mits_spirit_intrinsic_pointer(binding, field, source, page):
    """Admit only the original-page Watcher, Ally and Free Spirit rule fields stored in intrinsic.

    This is a location check, not value, transaction, or custody acceptance.
    """
    identity = {
        'id': 'source.mits', 'catalog': 'FASA7907', 'publisher': 'FASA Corporation',
        'edition': 'SR3', 'physical_pages': 178, 'manifest': 'sources/manifests/MitS.yml',
        'sha256': 'd96829f0393ed61052d7d7b8ab9e355c37156788dd5594ff4bd1e30df6eed427',
    }
    if not all(isinstance(x, dict) for x in (binding, field, source, page)):
        return False
    if any(type(source.get(k)) is not type(v) or source.get(k) != v for k, v in identity.items()):
        return False
    if (field.get('class') != 'rule_exact' or field.get('kind') != 'rule' or
            binding.get('mode', 'source_local') != 'source_local'):
        return False
    printed, pdf = page.get('printed'), page.get('pdf')
    path, pointer = binding.get('path'), binding.get('pointer')
    if (type(printed) is not int or type(pdf) is not int or pdf != printed + 1 or
            not isinstance(path, str) or not isinstance(pointer, str)):
        return False
    allowed = {
        ('entities/spirits/watcher.yml', 100): {'/intrinsic/karma_points_maximum'},
        ('entities/spirits/watcher.yml', 101): {
            '/intrinsic/attributes/rating_basis', '/intrinsic/plane',
            '/intrinsic/materialization', '/intrinsic/metaplanar_travel',
            '/intrinsic/astral_attack', '/intrinsic/physical_damage',
        },
        ('entities/spirits/ally.yml', 110): {
            '/intrinsic/physical_attributes_at_creation', '/intrinsic/mental_attributes_at_creation',
        },
        ('entities/spirits/ally.yml', 111): {
            '/intrinsic/karma_pool_initial', '/intrinsic/karma_pool_maximum',
        },
        ('entities/spirits/free-spirit.yml', 114): {'/intrinsic/initial_spirit_energy'},
    }
    return pointer in allowed.get((path, printed), ())


def substantive_pointer(binding, field, source=None, page=None):
    pointer, path = binding.get('pointer'), binding.get('path')
    if not isinstance(pointer, str) or not safe_git_path(path):
        return False
    if pointer.startswith('/data/') and len(pointer) > len('/data/'):
        return True
    if target_matrix_table_pointer(binding, field, source, page):
        return True
    if corporate_download_pointer(binding, field, source, page):
        return True
    if mits_elemental_pointer(binding, field, source, page):
        return True
    if mits_spirit_intrinsic_pointer(binding, field, source, page):
        return True
    return (binding.get('mode', 'source_local') == 'source_local' and
            field.get('class') == 'equipment_stat' and path.startswith('entities/') and
            pointer.startswith('/intrinsic/') and len(pointer) > len('/intrinsic/'))


def mm_registration(source, record, plan, confirm, baseline_sha, entry, pointer):
    """The observed nested M&M schema omits content_class but pins candidate bytes.

    Require exact class on the independent record and source review elsewhere;
    this does not infer a class from a summary or fill an absent field.
    """
    require(source['manifest'] == MM and source['id'] == MM_SOURCE and source['sha256'] == MM_SHA,
            'mm_registration_original_identity_mismatch')
    require(re.fullmatch(r'/source_field_review/confirmed_[A-Za-z0-9_]+/records/(0|[1-9][0-9]*)', pointer),
            'mm_registration_unsupported_pointer')
    keys = {'id', 'path', 'printed', 'pdf', 'commit', 'blob', 'baseline_sha256', 'candidate_sha256', 'immutable_sha256', 'gate', 'fields'}
    require(set(entry) == keys, 'mm_registration_unsupported_entry_schema')
    require(record['source'] == MM_SOURCE and record['edition_scope'] == 'SR3' and
            len(record['content_class']) == 1 and record['content_class'][0] in {'rule_exact', 'rule_procedure', 'equipment_stat', 'character_option', 'campaign_guidance'},
            'mm_registration_record_class_or_edition_mismatch')
    expected = {'id': record['id'], 'path': plan['path'], 'printed': record['printed_pages'],
                'pdf': record['pdf_pages'], 'commit': confirm['commit_sha'], 'blob': confirm['readback_blob_sha'],
                'baseline_sha256': baseline_sha, 'candidate_sha256': plan['candidate_sha256'],
                'immutable_sha256': plan['immutable_sha256'], 'gate': 'verified'}
    require(all(type(entry[k]) is type(v) and entry[k] == v for k, v in expected.items()),
            'mm_registration_exact_evidence_mismatch')
    require(isinstance(entry['fields'], str) and entry['fields'].strip(), 'mm_registration_scope_missing')
    return True


def wastelands_registration(source, record, plan, confirm, entry, pointer):
    """Bind the exact ten-field Wastelands inline registration; no alias guessing."""
    require(source['manifest'] == 'sources/manifests/TargetWastelands.yml'
            and source['id'] == 'source.fanpro-10653' and source['edition'] == 'SR3'
            and source['sha256'] == '31db497dcbe649eda35b596ed2dff9475241518027137c65f35ea720b03d0c6b',
            'wastelands_registration_source_mismatch')
    require(re.fullmatch(r'/verified_semantic_records/(0|[1-9][0-9]*)', pointer),
            'wastelands_registration_pointer_mismatch')
    require(record['source'] == source['id'] and record['edition_scope'] == 'SR3'
            and len(record['content_class']) == 1, 'wastelands_registration_record_mismatch')
    expected = {'id': record['id'], 'path': plan['path'], 'printed_pages': record['printed_pages'],
                'pdf_pages': record['pdf_pages'], 'content_class': record['content_class'][0],
                'commit_sha': confirm['commit_sha'], 'blob_sha': confirm['readback_blob_sha'],
                'candidate_sha256': plan['candidate_sha256'], 'immutable_sha256': plan['immutable_sha256'],
                'gate_status': 'verified'}
    require(isinstance(entry, dict) and set(entry) == set(expected),
            'wastelands_registration_schema_mismatch')
    require(all(type(entry[k]) is type(v) and entry[k] == v for k, v in expected.items()),
            'wastelands_registration_exact_evidence_mismatch')
    return True
