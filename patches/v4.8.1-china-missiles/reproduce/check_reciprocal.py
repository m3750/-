"""Read-only Sea Power v4.8.1 compatibility check for selected installed game loadouts.

Run next to audit.py with the same inputs and the distributed patch ZIP:
    python reproduce/check_reciprocal.py INPUTS PATCH.zip OUTPUT.csv

This checks the ship-target classification and the catalogue's TargetTooFast comparison.
It does not play a battle or compute how often a missile hits. The tested reader is
Seapower-Scripts.dll SHA-256 5e9d1a19fb48fefdc1647eeab028021085dc3f34d6151591ec2c6865503a8b44.
"""
import csv
import json
import sys
from pathlib import Path
from zipfile import ZipFile

from audit import fields, links, m, native, read, sha

CHINESE = (
    ('055형 2020 (Modern PLAN)', 'd9_review_531_plan_type_055_2020',
     'plan_yj-20', 'plan_yj-18a', 'plan_hhq-9b'),
    ('055형 후기 (RSA)', 'd9_dcm_if_477_plan_ddg_type_055_late_rsa',
     'plan_yj_20', 'plan_yj18', 'plan_hhq_9b'),
)
WESTERN = (
    ('알레이버크 Flight I 2016', 'd9_review_913_usn_ddg_arleigh_burke_flight1_2016',
     'usn_rim_174a', 'usn_rgm_84d', 'SM-6A'),
    ('알레이버크 Flight I 2025', 'd9_review_914_usn_ddg_arleigh_burke_flight1_2025',
     'usn_rim_174b', 'usn_rgm_84d', 'SM-6B'),
)

def mounted_rounds(unit, original_ids, rules):
    mounts = set(x for values in links(fields(m.ini(unit))).values() for x in values)
    unit_rules = rules['units'].get(unit, {}).get('map', {})
    result = {}
    for original in original_ids:
        if original not in mounts:
            raise ValueError(f'{unit}: missing mount {original}')
        rel = 'ammunition/' + original + '.ini'
        sources = [native[rel][sid] for sid in m.cat['sources'][unit] if sid in native[rel]]
        if len(sources) != 1:
            raise ValueError(f'{unit}: ambiguous source {original}')
        data = read(sources[0])
        config = fields(data)
        if original in unit_rules:
            private = rules['rounds'][unit_rules[original]]
            if sha(data) != private['before']:
                raise ValueError(f'{original}: source differs from installed patch recipe')
            for section, key, old, new in private['edits']:
                pair = section.lower(), key.lower()
                if config.get(pair) != old:
                    raise ValueError(f'{original}: patch input field differs')
                config[pair] = new
        result[original] = config
    return result

def check(attacker, defense, incoming, interceptor, attack_name, defense_name):
    if incoming.get(('general', 'type'), '').lower() != 'missile':
        raise ValueError('Not a missile')
    roles = [incoming.get(('general', key), '').lower() for key in ('targettype', 'secondarytargettype')]
    if 'asuw' not in roles or interceptor['general', 'targettype'].lower() != 'aaw':
        raise ValueError('Surface attack or defending loadout not confirmed')
    if float(interceptor['warheaddata', 'killprobability']) <= 0:
        raise ValueError('Defending round has no positive game interception roll')
    # Mirrors the game catalogue ProfileForMissile's speed selection and the strict
    # threshold in AddEngagementIssues. Live play compares the actual object speed.
    max_game_speed = float(incoming.get(('guidance', 'maxvelocity'), 540))
    catalogue_speed = float(incoming.get(('guidance', 'terminalvelocity'), max_game_speed))
    if catalogue_speed <= 0:
        catalogue_speed = max_game_speed
    warning = catalogue_speed > float(interceptor.get(('guidance', 'maxattackvelocity'), 3.402823e38))
    return [attacker, attack_name, defense, defense_name, '대상 가능',
            'TargetTooFast 기준 초과' if warning else '해당 속도 경고 기준 이내', '실교전 미검증']

def main():
    with ZipFile(sys.argv[2]) as archive:
        rules = json.loads(archive.read('DCM90s_v4.8.1/tools/rules.json'))
    rows = []
    for east, unit, yj20, yj18, hhq in CHINESE:
        cn = mounted_rounds(unit, (yj20, yj18, hhq), rules)
        for west, vessel, sm, harpoon, sm_name in WESTERN:
            us = mounted_rounds(vessel, (sm, harpoon), rules)
            rows.extend((
                check(east, west, cn[yj20], us[sm], 'YJ-20', sm_name),
                check(east, west, cn[yj18], us[sm], 'YJ-18 계열', sm_name),
                check(west, east, us[harpoon], cn[hhq], 'RGM-84D 하푼', 'HHQ-9B'),
                check(west, east, us[sm], cn[hhq], sm_name+' (대함)', 'HHQ-9B')
            ))
    output = Path(sys.argv[3])
    with output.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['공격 측 게임 함형', '공격 탄종', '방어 측 게임 함형', '방어 탄종',
                         '함정 표적 발사 시 분류', '게임 도감 대표값으로 본 경고', '실전투 결과'])
        writer.writerows(rows)
    print(f'{len(rows)} loadout pairs verified, {sum(row[5].startswith("TargetTooFast") for row in rows)} catalogue warnings')

if __name__ == '__main__':
    main()
