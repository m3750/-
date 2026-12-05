"""Build two independent local Sea Power editor mods from the reviewed Workshop ZIPs.

Usage: python build.py 3841538558.zip 3374378804.zip OUTPUT.zip
Requires Python 3.9+ and Pillow. No game or Steam directory is modified.
"""
import argparse
import hashlib
import io
import re
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

from PIL import Image

POL = 'sov_polnocny_c'
HAI = 'roc_ptg_haiou'
HERE = Path(__file__).resolve().parent
DIGESTS = {
    POL: '2887059a832ff0571970365322f65128dfc55b7726d17ff93c2639960bdef384',
    HAI: 'e28d536bce1376256f57b5020dde6796d1512d8b5edc71a8a89c89e39c3d6b8d',
}
TITLES = {POL: '프로젝트 773 폴노츠니-C급 상륙함', HAI: '하이오우급 미사일정'}


def load_source(path, key):
    with ZipFile(path) as archive:
        names = [i.filename for i in archive.infolist() if not i.is_dir()]
        if len(names) != len(set(names)):
            raise ValueError(f'Duplicate entry in {path}')
        files = {name: archive.read(name) for name in names}
    digest = hashlib.sha256()
    for name, blob in sorted(files.items()):
        digest.update(name.encode() + b'\0' + hashlib.sha256(blob).digest())
    if digest.hexdigest() != DIGESTS[key]:
        raise ValueError(f'Unexpected source revision for {key}')
    return files


def encode_ini(value):
    return (value.strip().replace('\r\n', '\n').replace('\n', '\r\n') + '\r\n').encode('utf-8')


def section(raw, name):
    text = raw.decode('utf-8-sig').replace('\r\n', '\n')
    match = re.search(r'(?ms)^\[' + re.escape(name) + r'\][^\n]*\n(.*?)(?=^\[|\Z)', text)
    if not match:
        raise ValueError('Missing section ' + name)
    return {k.strip(): v.split('//', 1)[0].strip() for line in match[1].splitlines()
            if not line.lstrip().startswith(('#', ';', '//')) and '=' in line
            for k, v in [line.split('=', 1)]}


def add_extension(files, folder, target, key, name, values):
    path = f'{folder}/dcm90_{key}_{target}.ini'
    lines = [f'#!extend {folder}/{target}.ini', '', f'[{name}]']
    lines.extend(f'{k}={v}' for k, v in values.items())
    files[path] = encode_ini('\n'.join(lines))


def prepare_hai(files):
    # The source uses common filenames and includes unrelated stock mine strings.
    for filename, name, allowed in [
        ('vessel_names', HAI, None),
        ('unit_class_names', 'DisplayClassNames', ['HaiOu_ptg']),
        ('ammunition_names', 'AmmunitionNames', ['roc_hf-1']),
    ]:
        data = section(files.pop('language_en/' + filename + '.ini'), name)
        if allowed:
            data = {k: data[k] for k in allowed}
        add_extension(files, 'language_en', filename, HAI, name, data)
    detector = section(files.pop('systems/sensors.ini'), 'AN/SPG-21A')
    add_extension(files, 'systems', 'sensors', HAI, 'AN/SPG-21A', detector)

    main = 'vessels/' + HAI + '.ini'
    assert files[main].count(b'IsMountRotatable=Falsee\r\n') == 2
    files[main] = files[main].replace(b'IsMountRotatable=Falsee\r\n', b'IsMountRotatable=False\r\n')
    variants = 'vessels/' + HAI + '_variants.ini'
    lines = files[variants].decode('utf-8-sig').splitlines()
    assert Counter(lines)['Nation=US'] == 51
    # The source hull defines neither a Flag1 nor an Emblem attachment. Preserve Hullnumber.
    unused = {'NationFlagReference=Flag1', 'EmblemReference=Emblem',
              'ResourcesFlagFolder=ships/materials/textures/', 'FlagTexture=flag_us'}
    lines = ['Nation=RoC' if line == 'Nation=US' else line for line in lines if line not in unused]
    # Only the class service span is known. Individual hull dates are not supplied.
    lines.insert(lines.index('[Default]') + 1, 'ServiceDate=1979|2012')
    files[variants] = encode_ini('\n'.join(lines))


def add_korean(files, key):
    if key == POL:
        src = 'language_en/sov_polnocny_c_vessel_names.ini'
        strings = {
            'Type': 'SDK,중형 상륙함', 'Default': '프로젝트 773 중형 상륙함,프로젝트 773',
            'NatoDefault': '폴노츠니-C급 상륙함,폴노츠니-C급',
            'DefaultDescription': '그단스크에서 건조된 소련 해군의 중형 상륙함. 함수의 문과 램프로 병력과 차량을 내린다. 게임에서는 AK-230 함포와 WM-18 로켓 발사대를 갖춘 8척을 선택할 수 있다.',
        }
        add_extension(files, 'language_ko', 'systemgroups', key, 'SystemNames',
                      {'sov_polnocny_c_wm18': 'WM-18|WM-18A 140mm 상륙지원 로켓 발사대'})
        add_extension(files, 'language_ko', 'ammunition_names', key, 'AmmunitionNames',
                      {'sov_polnocny_c_m14of': 'M-14-OF,M-14-OF 140mm 로켓,다연장 로켓,WM-18 발사대에서 사용하는 상륙지원용 로켓.'})
    else:
        src = 'language_en/dcm90_roc_ptg_haiou_vessel_names.ini'
        strings = {
            'Type': 'PTG,미사일정', 'Default': '하이오우급 미사일정,하이오우급',
            'DefaultDescription': '대만 해군이 드보라급을 바탕으로 건조한 소형 미사일정. 슝펑 1형 대함미사일 2발과 기관포를 탑재한다.',
        }
        add_extension(files, 'language_ko', 'unit_class_names', key, 'DisplayClassNames',
                      {'HaiOu_ptg': '하이오우급 미사일정'})
        add_extension(files, 'language_ko', 'ammunition_names', key, 'AmmunitionNames',
                      {'roc_hf-1': 'HF-1,슝펑 1형,대함미사일,대만 해군의 하이오우급에 탑재된 대함미사일.'})
    english = section(files[src], key)
    for field, value in english.items():
        if re.fullmatch(r'Variant\d+', field):
            strings[field] = value.replace('Hai Ou ', '하이오우 ')
    if strings.keys() != english.keys():
        raise ValueError('Incomplete vessel translation: ' + key)
    add_extension(files, 'language_ko', 'vessel_names', key, key, strings)
    info = files['_info.ini'].decode('utf-8-sig').rstrip()
    info = re.sub(r'(?m)^Name=([^\r\n]+)', r'Name=[DCM90s editor] \1', info, count=1)
    files['_info.ini'] = encode_ini(info + '\n\n[Language_ko]\nName=[DCM90s 에디터] ' + TITLES[key] +
                                    '\nDescription=' + strings['DefaultDescription'])


def prepare(path, key):
    files = load_source(path, key)
    if key == HAI:
        prepare_hai(files)
    add_korean(files, key)
    photo = 'sov_polnocny_c_preview.jpg' if key == POL else 'HaiOu-class_thumbnail.jpg'
    with Image.open(io.BytesIO(files[photo])) as image:
        output = io.BytesIO()
        image.convert('RGB').save(output, 'PNG')
        files['ui/profiles/' + key + '.png'] = output.getvalue()
    return files


def build(polnocny_zip, haiou_zip, target):
    if target.exists():
        raise FileExistsError(target)
    mods = [('DCM90s_Test_773', prepare(polnocny_zip, POL)),
            ('DCM90s_Test_HaiOu', prepare(haiou_zip, HAI))]
    with TemporaryDirectory(dir=target.parent) as temporary:
        staging = Path(temporary) / 'pair.zip'
        with ZipFile(staging, 'w', ZIP_DEFLATED) as output:
            for folder, files in mods:
                for name, data in sorted(files.items()):
                    output.writestr(folder + '/' + name, data)
            for name in ['사용법.txt', '검수결과.md']:
                output.writestr(name, (HERE / name).read_bytes())
        with ZipFile(staging) as result:
            if result.testzip() is not None:
                raise ValueError('Output ZIP failed CRC check')
        with staging.open('rb') as staged, target.open('xb') as dest:
            import shutil
            shutil.copyfileobj(staged, dest)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for param in ('polnocny_zip', 'haiou_zip', 'target'):
        p.add_argument(param, type=Path)
    opts = p.parse_args()
    build(opts.polnocny_zip, opts.haiou_zip, opts.target)
