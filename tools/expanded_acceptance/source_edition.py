"""Explicit source-edition identities; never infer edition from substrings."""

# The observed FanPro10662 manifest uses the long printed edition label.
# The review protocol keeps its canonical SR3 lineage token. No other source
# receives this exception and no record or manifest bytes are normalized.
RIGGER_REVISED = ('source.fanpro-10662', 'FanPro10662', 'FanPro',
                  'sources/manifests/Rigger3Revised.yml')
RIGGER_SCOPE = 'FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition'
RIGGER_LABEL = 'Shadowrun Third Edition'
# Exact additional labels observed in the independently verified original-source
# p13, p16 and pp24-25 transactions; require full nested publication identity.
RIGGER_ADDITIONAL_SCOPES = (
    'FanPro Rigger 3 Revised, FanPro10662, Shadowrun Third Edition fictional tabletop RPG',
    'FanPro Rigger 3 Revised, Shadowrun Third Edition, FanPro10662, fictional tabletop RPG',
)


# Original-source-pinned catalog qualification records, printed pp185-190.
# This label and publication schema bind edition only, never receipt custody.
RIGGER_CATALOG_SCOPE = 'Shadowrun Third Edition, FanPro Rigger 3 Revised (FanPro10662)'
RIGGER_CATALOG_SHA = '88c3670ad4f39efebb1ee0545c222e4153bc4a5e1114e138e063e4f845a36909'
RIGGER_CATALOG_RECORDS = {
    'equipment.vehicles.r3-revised-medical-aircraft-catalog-qualifications-p185-186': ('185-186', '187-188'),
    'equipment.vehicles.r3-revised-princess-victoria-minimum-crew-p188': ('188', '190'),
    'equipment.vehicles.r3-revised-submersible-operating-qualifications-p189-190': ('189-190', '191-192'),
    'equipment.vehicles.r3-revised-eagle-market-economy-p191': ('191', '193'),
}


# Exact existing numbered-page registrations with alternate editorial labels.
# These bindings resolve edition identity only, not source or receipt acceptance.
RIGGER_NUMBERED_RECORDS = {
    'equipment.gear.r3-revised-new-toys-p90-lower-table-dashes':
        ('FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG',
         '90', '92', 'equipment_stat', False),
    'equipment.gear.r3-revised-new-toys-p90-market-dashes':
        ('FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG',
         '90', '92', 'equipment_stat', False),
    'rule.drones.r3-revised-autonomous-matrix-limits-p44':
        ('FanPro Rigger 3 Revised, Shadowrun Third Edition, FanPro10662, fictional tabletop RPG, printed p44/PDF46.',
         '44', '46', 'rule_exact', True),
    'rule.drones.r3-revised-multiple-rigger-qualifications-p42-43':
        ('FanPro Rigger 3 Revised, Shadowrun Third Edition, FanPro10662, original fictional tabletop RPG, printed pp42-43/PDF44-45.',
         '42-43', '44-45', 'rule_exact', True),
    'rule.drones.r3-revised-robot-pool-qualifications-p44':
        ('FanPro Rigger 3 Revised, Shadowrun Third Edition, FanPro10662, fictional tabletop RPG, original printed p44/PDF46.',
         '44', '46', 'rule_exact', True),
    'rule.drones.r3-revised-subscriber-configuration-qualifications-p42':
        ('FanPro Rigger 3 Revised, Shadowrun Third Edition, FanPro10662, original fictional tabletop RPG, printed p42/PDF44.',
         '42', '44', 'rule_exact', True),
    'rule.rigging.r3-revised-footprint-scope-example-p83':
        ('FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG',
         '83', '85', 'rule_exact', False),
    'rule.security.r3-revised-ccss-access-game-timing-p49-50':
        ('FanPro Rigger 3 Revised, Shadowrun Third Edition, FanPro10662, fictional tabletop RPG, printed pp49-50/PDF51-52.',
         '49-50', '51-52', 'rule_exact', True),
    'rule.security.r3-revised-ccss-decker-qualifications-p50':
        ('FanPro Rigger 3 Revised, Shadowrun Third Edition, FanPro10662, fictional tabletop RPG, printed p50/PDF52.',
         '50', '52', 'rule_exact', True),
    'rule.security.r3-revised-ccss-perception-test-qualifications-p48':
        ('FanPro Rigger 3 Revised, Shadowrun Third Edition, FanPro10662, fictional tabletop RPG, printed p48/PDF50.',
         '48', '50', 'rule_exact', True),
    'rule.security.r3-revised-ccss-rating-component-qualifications-p46':
        ('FanPro Rigger 3 Revised, Shadowrun Third Edition, FanPro10662, fictional tabletop RPG, printed p46/PDF48.',
         '46', '48', 'rule_exact', True),
    'rule.security.r3-revised-ccss-rigger-combat-qualifications-p50':
        ('FanPro Rigger 3 Revised, Shadowrun Third Edition, FanPro10662, fictional tabletop RPG, printed p50/PDF52.',
         '50', '52', 'rule_exact', True),
    'rule.vehicles.r3-revised-extended-range-game-resolution-p56-57':
        ('FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG',
         '56-57', '58-59', 'rule_exact', False),
    'rule.vehicles.r3-revised-fictional-host-classifications-p17':
        ('FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG',
         '17', '19', 'rule_exact', False),
    'rule.vehicles.r3-revised-intermediate-design-examples-p111':
        ('FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG',
         '111', '113', 'rule_exact', False),
    'rule.vehicles.r3-revised-registration-insurance-p9':
        ('FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG',
         '9', '11', 'rule_exact', False),
}


def _numbered_edition_matches(source, record):
    if (source.get('edition') != 'SR3' or source.get('sha256') != RIGGER_CATALOG_SHA or
            type(source.get('physical_pages')) is not int or source['physical_pages'] != 210 or
            record.get('source') != source['id'] or not isinstance(record.get('id'), str)):
        return False
    entry = RIGGER_NUMBERED_RECORDS.get(record['id'])
    if entry is None:
        return False
    scope, printed, pdf, content_class, has_source_id = entry
    if (record.get('edition_scope'), record.get('printed_pages'), record.get('pdf_pages'),
            record.get('content_class')) != (scope, printed, pdf, [content_class]):
        return False
    expected = {'title': 'Rigger 3 Revised', 'publisher': 'FanPro',
                'catalog_number': 'FanPro10662', 'edition': RIGGER_LABEL,
                'source_pdf_sha256': RIGGER_CATALOG_SHA}
    if has_source_id:
        expected['source_id'] = source['id']
    data = record.get('data')
    return isinstance(data, dict) and data.get('publication') == expected


# Exact legal-publisher label confirmed on original printed p5/PDF7.
RIGGER_ECONOMY_ID = 'rule.vehicles.r3-revised-economy-table-source-conflict-p72-74'
RIGGER_ECONOMY_SCOPE = 'FanPro LLC, Rigger 3 Revised (FanPro10662), 2003, fictional Shadowrun Third Edition tabletop RPG'


def _economy_edition_matches(source, record):
    if (source.get('edition') != 'SR3' or source.get('sha256') != RIGGER_CATALOG_SHA or
            type(source.get('physical_pages')) is not int or source['physical_pages'] != 210 or
            record.get('source') != source['id'] or record.get('id') != RIGGER_ECONOMY_ID or
            (record.get('edition_scope'), record.get('printed_pages'), record.get('pdf_pages'),
             record.get('content_class')) != (RIGGER_ECONOMY_SCOPE, '72,74', '74,76', ['rule_exact'])):
        return False
    data = record.get('data')
    return isinstance(data, dict) and data.get('publication') == {
        'title': 'Rigger 3 Revised', 'publisher': 'FanPro LLC', 'catalog_number': 'FanPro10662',
        'edition': 'Shadowrun Third Edition, revised first printing 2003',
        'original_pdf_sha256': RIGGER_CATALOG_SHA,
    }


def _catalog_edition_matches(source, record):
    if (source.get('edition') != 'SR3' or source.get('sha256') != RIGGER_CATALOG_SHA or
            type(source.get('physical_pages')) is not int or source['physical_pages'] != 210 or
            record.get('source') != source['id'] or record.get('content_class') != ['equipment_stat'] or
            not isinstance(record.get('id'), str) or record['id'] not in RIGGER_CATALOG_RECORDS or
            (record.get('printed_pages'), record.get('pdf_pages')) != RIGGER_CATALOG_RECORDS[record['id']]):
        return False
    data = record.get('data')
    return isinstance(data, dict) and data.get('publication') == {
        'title': 'Rigger 3 Revised', 'publisher': 'FanPro', 'catalog': 'FanPro10662',
        'edition': RIGGER_LABEL, 'sha256': RIGGER_CATALOG_SHA,
    }


# Six exact original-registered catalog identities use distinct historical
# provenance layouts. These prove edition identity only: the validator still
# requires original field review, transaction receipts and index evidence.
RIGGER_ALT_CATALOG_RECORDS = {
    'equipment.vehicles.r3-revised-crawler-qualifications-p172-175':
        (RIGGER_LABEL, '172-175', '174-177', 'publication_and_hash'),
    'equipment.vehicles.r3-revised-blimp-skimmer-trailer-qualifications-p175':
        (RIGGER_LABEL, '175', '177', 'publication_and_hash'),
    'equipment.vehicles.r3-revised-autogyro-catalog-load-p184':
        (RIGGER_CATALOG_SCOPE, '184', '186', 'provenance'),
    'equipment.vehicles.r3-revised-uav-walker-table-qualifications-p177-178':
        (RIGGER_CATALOG_SCOPE, '177-178', '179-180', 'provenance'),
    'equipment.vehicles.r3-revised-hsct-efa-field-qualifications-p179-180':
        (RIGGER_CATALOG_SCOPE, '179-180', '181-182', 'provenance'),
    'equipment.vehicles.r3-revised-rotorcraft-market-qualifications-p183-184':
        (RIGGER_CATALOG_SCOPE, '183-184', '185-186', 'provenance'),
}


def _alternate_catalog_edition_matches(source, record):
    if (_identity(source) != RIGGER_REVISED or source.get('edition') != 'SR3' or
            source.get('sha256') != RIGGER_CATALOG_SHA or
            type(source.get('physical_pages')) is not int or source['physical_pages'] != 210 or
            record.get('source') != source['id'] or record.get('content_class') != ['equipment_stat'] or
            not isinstance(record.get('id'), str)):
        return False
    entry = RIGGER_ALT_CATALOG_RECORDS.get(record['id'])
    if entry is None:
        return False
    scope, printed, pdf, layout = entry
    if (record.get('edition_scope'), record.get('printed_pages'), record.get('pdf_pages')) != (scope, printed, pdf):
        return False
    data = record.get('data')
    if not isinstance(data, dict):
        return False
    # Reject mixed/contradictory aliases rather than accepting the first one.
    identity_keys = {'publication', 'provenance', 'source_sha256',
                     'source_pdf_sha256', 'original_pdf_sha256',
                     'original_file_sha256', 'sha256', 'source_id',
                     'catalog', 'catalog_number', 'publisher', 'edition', 'title'}
    expected_publication = {'title': 'Rigger 3 Revised', 'publisher': 'FanPro',
                            'catalog': 'FanPro10662', 'edition': RIGGER_LABEL}
    if layout == 'publication_and_hash':
        return (identity_keys.intersection(data) == {'publication', 'source_sha256'} and
                data['publication'] == expected_publication and
                data['source_sha256'] == RIGGER_CATALOG_SHA)
    expected_provenance = {'publication': 'Rigger 3 Revised', 'publisher': 'FanPro',
                           'catalog': 'FanPro10662', 'edition': RIGGER_LABEL,
                           'source_pdf_sha256': RIGGER_CATALOG_SHA}
    return (identity_keys.intersection(data) == {'provenance'} and
            data['provenance'] == expected_provenance)


# Exact rule-record provenance layouts. Page/record/class and full nested
# identity are mandatory; this does not waive any receipt or field binding.
# The p30-32 special-sensor range includes unnumbered artwork (PDF33) and
# is deliberately excluded pending explicit page-binding adjudication.
RIGGER_RULE_PROVENANCE_RECORDS = {
    'rule.vehicles.r3-revised-accessory-operational-qualifications-p149-152': ('149-152', '151-154', 'rule_exact'),
    'rule.vehicles.r3-revised-medical-clinic-specifications-p152-153': ('152-153', '154-155', 'rule_exact'),
    'rule.vehicles.r3-revised-seat-configuration-p153-154': ('153-154', '155-156', 'rule_exact'),
    'rule.vehicles.r3-revised-sidecar-spotlight-tire-qualifications-p154-155': ('154-155', '156-157', 'rule_exact'),
    'rule.vehicles.r3-revised-sidecar-medium-cost-p154': ('154', '156', 'rule_exact'),
    'rule.vehicles.r3-revised-ship-flux-qualifications-p32': ('32', '34', 'rule_exact'),
    'rule.rigging.r3-revised-ed-ecd-resolution-qualifications-p32-33': ('32-33', '34-35', 'rule_exact'),
    'rule.rigging.r3-revised-sonar-mode-qualifications-p33-34': ('33-34', '35-36', 'rule_exact'),
    'rule.rigging.r3-revised-sonar-environment-qualifications-p34-35': ('34-35', '36-37', 'rule_exact'),
    'rule.rigging.r3-revised-infiltration-game-qualifications-p36-37': ('36-37', '38-39', 'rule_procedure'),
    'rule.rigging.r3-revised-miji-effect-qualifications-p38-40': ('38-40', '40-42', 'rule_procedure'),
    'rule.rigging.r3-revised-miji-recovery-qualifications-p40': ('40', '42', 'rule_exact'),
}


def _rule_provenance_edition_matches(source, record):
    if (_identity(source) != RIGGER_REVISED or source.get('edition') != 'SR3' or
            source.get('sha256') != RIGGER_CATALOG_SHA or
            type(source.get('physical_pages')) is not int or source['physical_pages'] != 210 or
            record.get('source') != source['id'] or not isinstance(record.get('id'), str)):
        return False
    entry = RIGGER_RULE_PROVENANCE_RECORDS.get(record['id'])
    if entry is None:
        return False
    printed, pdf, content_class = entry
    if (record.get('edition_scope'), record.get('printed_pages'), record.get('pdf_pages'),
            record.get('content_class')) != (
                'FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG',
                printed, pdf, [content_class]):
        return False
    data = record.get('data')
    if not isinstance(data, dict):
        return False
    identity_keys = {'publication', 'provenance', 'source_sha256',
                     'source_pdf_sha256', 'original_pdf_sha256',
                     'original_file_sha256', 'sha256', 'source_id',
                     'catalog', 'catalog_number', 'publisher', 'edition', 'title'}
    return (identity_keys.intersection(data) == {'provenance'} and
            data['provenance'] == {
                'publication': 'Rigger 3 Revised', 'publisher': 'FanPro',
                'catalog_number': 'FanPro10662', 'edition': RIGGER_LABEL,
                'source_pdf_sha256': RIGGER_CATALOG_SHA,
            })


# Older source-local records declare SR3 in the exact root scope and use the
# original PDF digest under a legacy provenance key. These eleven identities
# were checked against the original revised-edition title/credits and folios.
# This adapter does not prove original mechanics, receipt custody, or closure.
RIGGER_LEGACY_HASH_RECORDS = {
    'rule.vehicles.r3-revised-protective-system-qualifications-p131-134': ('131-134', '133-136', 'rule_exact', 'provenance'),
    'rule.vehicles.r3-revised-signature-qualifications-p134-135': ('134-135', '136-137', 'rule_exact', 'historical_provenance'),
    'rule.vehicles.r3-revised-ammunition-bin-game-qualifications-p135-136': ('135-136', '137-138', 'rule_exact', 'provenance'),
    'rule.vehicles.r3-revised-mount-table-cost-qualifications-p136-139': ('136-139', '138-141', 'rule_exact', 'provenance'),
    'rule.vehicles.r3-revised-turret-table-and-qualifications-p140-142': ('140-142', '142-144', 'rule_exact', 'provenance'),
    'rule.vehicles.r3-revised-drone-software-qualifications-p142-143': ('142-143', '144-145', 'rule_exact', 'provenance'),
    'rule.vehicles.r3-revised-electronic-system-qualifications-p143-148': ('142-148', '144-150', 'rule_exact', 'provenance'),
    'rule.vehicles.r3-revised-electronic-table-qualifications-p144-148': ('144-148', '146-150', 'rule_exact', 'provenance'),
    'rule.vehicles.r3-revised-common-electronic-cf-p146': ('146', '148', 'rule_exact', 'provenance'),
    'equipment.vehicles.r3-revised-chopper-market-and-capacity-p158': ('158', '160', 'equipment_stat', 'direct_hash'),
    'equipment.vehicles.r3-revised-racing-bike-fuel-market-p159': ('159', '161', 'equipment_stat', 'direct_hash'),
}


def _legacy_hash_edition_matches(source, record):
    if (_identity(source) != RIGGER_REVISED or source.get('edition') != 'SR3' or
            source.get('sha256') != RIGGER_CATALOG_SHA or
            type(source.get('physical_pages')) is not int or source['physical_pages'] != 210 or
            record.get('source') != source['id'] or not isinstance(record.get('id'), str)):
        return False
    entry = RIGGER_LEGACY_HASH_RECORDS.get(record['id'])
    if entry is None:
        return False
    printed, pdf, cls, layout = entry
    if (record.get('edition_scope'), record.get('printed_pages'), record.get('pdf_pages'),
            record.get('content_class')) != (
                'FanPro Rigger 3 Revised (FanPro10662), Shadowrun Third Edition fictional tabletop RPG',
                printed, pdf, [cls]):
        return False
    data = record.get('data')
    if not isinstance(data, dict):
        return False
    identity_keys = {'publication', 'provenance', 'source_sha256',
                     'source_pdf_sha256', 'original_pdf_sha256',
                     'original_file_sha256', 'sha256', 'source_id',
                     'catalog', 'catalog_number', 'publisher', 'edition', 'title'}
    if layout == 'direct_hash':
        return (identity_keys.intersection(data) == {'source_pdf_sha256'} and
                data['source_pdf_sha256'] == RIGGER_CATALOG_SHA)
    expected = {'publication': 'Rigger 3 Revised', 'publisher': 'FanPro',
                'catalog_number': 'FanPro10662', 'source_sha256': RIGGER_CATALOG_SHA}
    if layout == 'historical_provenance':
        expected.update(historical_comparison='FASA7910 Rigger 3, printed/PDF134–135',
                        historical_sha256='0857d118371309c73e5393caa0849a94ec11e1c0009c2eda8fa56169e515e860')
    return identity_keys.intersection(data) == {'provenance'} and data['provenance'] == expected


def _identity(source):
    return tuple(source.get(k) for k in ('id', 'catalog', 'publisher', 'manifest'))


def manifest_edition_matches(source, manifest):
    """Compare canonical review edition with the exact source manifest label."""
    expected = source.get('edition')
    actual = manifest.get('edition')
    if expected not in ('SR2', 'SR3'):
        return False
    if _identity(source) == RIGGER_REVISED:
        return (expected == 'SR3' and actual in ('SR3', RIGGER_LABEL) and
                tuple(manifest.get(k) for k in ('id', 'catalog_number', 'publisher')) == RIGGER_REVISED[:3])
    return actual == expected


def record_edition_matches(source, record):
    """Narrow record-scope guard for the explicitly mapped source only."""
    if _identity(source) != RIGGER_REVISED:
        return True  # Other sources retain existing editorial scope gates.
    scope = record.get('edition_scope')
    if isinstance(record.get('id'), str) and record['id'] in RIGGER_LEGACY_HASH_RECORDS:
        return _legacy_hash_edition_matches(source, record)
    if isinstance(record.get('id'), str) and record['id'] in RIGGER_ALT_CATALOG_RECORDS:
        return _alternate_catalog_edition_matches(source, record)
    if isinstance(record.get('id'), str) and record['id'] in RIGGER_RULE_PROVENANCE_RECORDS:
        return _rule_provenance_edition_matches(source, record)
    if isinstance(record.get('id'), str) and record['id'] in RIGGER_NUMBERED_RECORDS:
        return _numbered_edition_matches(source, record)
    if record.get('id') == RIGGER_ECONOMY_ID:
        return _economy_edition_matches(source, record)
    if scope == RIGGER_CATALOG_SCOPE:
        return _catalog_edition_matches(source, record)
    if (source.get('edition') != 'SR3' or record.get('source') != source.get('id') or
            scope not in (RIGGER_SCOPE, *RIGGER_ADDITIONAL_SCOPES)):
        return False
    data = record.get('data')
    if not isinstance(data, dict):
        return False
    if 'publication' not in data:
        return scope == RIGGER_SCOPE  # Prior exact-label policy is unchanged.
    publication = data['publication']
    if not isinstance(publication, dict):
        return False
    expected = {'title': 'Rigger 3 Revised', 'publisher': 'FanPro',
                'catalog_number': 'FanPro10662', 'edition': RIGGER_LABEL,
                'source_id': source['id'], 'source_pdf_sha256': source['sha256'],
                'original_file_sha256': source['sha256']}
    if scope in RIGGER_ADDITIONAL_SCOPES and not all(k in publication for k in
            ('title', 'publisher', 'catalog_number', 'edition', 'source_pdf_sha256')):
        return False
    # Do not allow any supplied publication identity to contradict its source.
    return all(k not in publication or publication[k] == v for k, v in expected.items())
