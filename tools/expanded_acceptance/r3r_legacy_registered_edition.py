"""Exact registered R3R source identities for six legacy records.

Called only AFTER the full validator has verified the original transaction,
editorial attestation and index evidence. A historical index is not a substitute
for those checks. This helper resolves edition identity, not source coverage.
"""
import subprocess
from source_edition import RIGGER_REVISED, RIGGER_CATALOG_SHA, manifest_edition_matches
from index_transition import verify

# path: (record id, exact blob, semantic commit, index commit, index pointer,
#        edition scope, printed pages, physical pages, content class)
REGISTERED = {
    'rules/vehicles/r3-revised-rare-vehicle-qualifications-p156-157.yml': (
        'rule.vehicles.r3-revised-rare-vehicle-qualifications-p156-157',
        '68c8aea2af0c183964b7f54ee2f2bdf29e978ef3',
        '65225f6b166e7a86fb9822b97e851c1f84d78e03',
        'ad4f205f6c2faa170c7cbf972d5ee95d61c3b9e9',
        '/verified_semantic_records/77',
        'FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG',
        '156-157',
        '158-159',
        'rule_exact',
    ),
    'rules/vehicles/r3-revised-vehicle-entry-code-legend-p157.yml': (
        'rule.vehicles.r3-revised-vehicle-entry-code-legend-p157',
        '9295822529bc625f9467795ea76d825f10a90322',
        '7235cb9e0607d9a092e9e862052abda1581d0d1b',
        'bfbe7369dbf5484ccd850900d4ea4d1ce1296e24',
        '/verified_semantic_records/78',
        'FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG',
        '157',
        '159',
        'rule_exact',
    ),
    'rules/vehicles/r3-revised-accessory-capacity-timing-qualifiers-p150-155.yml': (
        'rule.vehicles.r3-revised-accessory-capacity-timing-qualifiers-p150-155',
        'ccbc1c9fab16eea090c590671e996092a8e0cd8f',
        'ce2d5825b8c1f3ba14703af6bd1723d6df51bcb5',
        '7eb0d4cfb8014a99867d3a236ee11ff4383f52b7',
        '/verified_semantic_records/79',
        'FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG',
        '150-151,153,155',
        '152-153,155,157',
        'rule_exact',
    ),
    'equipment/vehicles/r3-revised-gmc-4201-heavy-transport-p169.yml': (
        'equipment.vehicles.r3-revised-gmc-4201-heavy-transport-p169',
        '77595f2843d7735fb8f0708ff4bf1c09275ec2be',
        '0ef98b639c602022e3e208d5569d9cf2eb60f1a4',
        '1d5e7f69e8eadf474220098aefbf0f86500c37ff',
        '/verified_semantic_records/89',
        'SR3 revised vehicle listing',
        '169',
        '171',
        'equipment_stat',
    ),
    'equipment/vehicles/r3-revised-tsarina-electric-speed-p169.yml': (
        'equipment.vehicles.r3-revised-tsarina-electric-speed-p169',
        'efd7578b8ac0e86e77dd8a1f263dc9a3f77c7ba4',
        '59d08cca7d2494be24721f33233e30daa244b937',
        '56f9a97362b9ec2a115e45809079b4033be8caa7',
        '/verified_semantic_records/90',
        'SR3 revised vehicle listing',
        '169',
        '171',
        'equipment_stat',
    ),
    'equipment/vehicles/r3-revised-docwagon-citymaster-folding-seats-p170.yml': (
        'equipment.vehicles.r3-revised-docwagon-citymaster-folding-seats-p170',
        'effa883f3fd4dda6ce0e911b3397cffc8c8e4fb6',
        'a5eaa1ea0b72f63ad11977fe4f1167e4ffacbfb7',
        'c8d58ec0fd52239cfea7b249bfe67b115f38c747',
        '/verified_semantic_records/91',
        'SR3 revised vehicle listing',
        '170',
        '172',
        'equipment_stat',
    ),
}


def matches(git, source, path, record, parse, ptr, blob, encoded):
    if (tuple(source.get(k) for k in ('id', 'catalog', 'publisher', 'manifest')) != RIGGER_REVISED or
            source.get('edition') != 'SR3' or source.get('sha256') != RIGGER_CATALOG_SHA or
            type(source.get('physical_pages')) is not int or source['physical_pages'] != 210 or
            path not in REGISTERED or not isinstance(record, dict)):
        return False
    rid, digest, semantic, index, pointer, scope, printed, pdf, cls = REGISTERED[path]
    if (record.get('id'), record.get('source'), record.get('edition_scope'), record.get('printed_pages'),
            record.get('pdf_pages'), record.get('content_class')) != (rid, source['id'], scope, printed, pdf, [cls]):
        return False
    mp = source['manifest']
    try:
        raw = git.read(path)
        if blob(raw) != digest or encoded(parse(raw)) != encoded(record):
            return False
        current = parse(git.read(mp))
        historic = parse(git.read(mp, index))
        for m in (current, historic):
            if (m.get('source_pdf_sha256') != RIGGER_CATALOG_SHA or
                    not manifest_edition_matches(source, m)):
                return False
        current_entry, historic_entry = ptr(current, pointer), ptr(historic, pointer)
        if (encoded(current_entry) != encoded(historic_entry) or
                current_entry.get('original_source_sha256') != RIGGER_CATALOG_SHA or
                current_entry.get('content_class') != cls or
                current_entry.get('gate') != 'verified' or
                tuple(current_entry.get(k) for k in ('id', 'path', 'commit', 'blob')) !=
                (rid, path, semantic, digest)):
            return False
        entries = current.get('verified_semantic_records', [])
        if sum(isinstance(e, dict) and (e.get('id') == rid or e.get('path') == path) for e in entries) != 1:
            return False
        verify(git, mp, index, pointer, (rid, path, semantic, digest), parse, ptr, blob)
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, subprocess.CalledProcessError):
        return False
    return True
