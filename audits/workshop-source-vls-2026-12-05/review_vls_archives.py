"""Reproduce both VLS review tables directly from the two Windows collector ZIPs."""
import argparse
import csv
import io
from collections import defaultdict
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from build_review import records
from check_vls import check, csv_bytes, references


def review(source, scan, out):
    out.mkdir(exist_ok=True,parents=True)
    inventory=[]
    with ZipFile(source) as raw, ZipFile(scan) as previous:
        files=records(previous,'파일목록.csv')
        units=records(previous,'유닛_INI_후보.csv')
        registered=set()
        for name in raw.namelist():
            if name.endswith('/DCM_UnitUnlock_Kotlin/dcm90_registry.tsv'):
                for row in csv.reader(io.TextIOWrapper(raw.open(name),encoding='utf-8-sig'),delimiter='\t'):
                    if len(row)==10: registered.add(row[8])
        owners=defaultdict(set)
        for f in files: owners[f['모드 내 경로'].casefold()].add(f['창작마당 ID'])
        for unit in units:
            key,wid,p=unit['파일 키'],unit['창작마당 ID'],PurePosixPath(unit['모드 내 경로'].casefold())
            if key.endswith('_(vls)') and p.parent.name=='vessels':
                image=wid in owners['ui/profiles/'+key+'.png']
                inventory.append((wid,key,unit['SHA256'],len(owners[str(p)]),'있음' if image else '미확인',
                                  '일치' if unit['SHA256'] in registered else '일치 없음'))
        header=['Workshop ID','유닛 키','함정 주 설정 SHA256','동일 함정 키 제공 모드 수','동일 키 미리보기','현재 등록표 주 설정 해시 일치']
        (out/'vls_targets.csv').write_bytes(csv_bytes(header,inventory))
        with TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            for name in raw.namelist():
                p=PurePosixPath(name)
                if len(p.parts)!=4 or p.parts[1]!='3847338228' or p.parts[2] not in ('systems','ammunition','vessels'): continue
                if p.suffix.casefold()!='.ini' or any(s in name for s in ('\\',':')) or '..' in p.parts: continue
                dst=root/p.parts[2]/p.name
                dst.parent.mkdir(exist_ok=True)
                dst.write_bytes(raw.read(name))
            system,ammo=references([('발러급 팩',root)])
            review_rows=[]
            for ship in sorted((root/'vessels').glob('*.ini')):
                if ship.stem.endswith('_variants'): continue
                review_rows.extend((ship.stem,*row) for row in check(ship,system,ammo))
            (out/'valour_vls.csv').write_bytes(csv_bytes(['함정','슬롯','시스템','정의 출처','탄창·탄종','파일 판정'],review_rows))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('sources',type=Path);p.add_argument('scan',type=Path);p.add_argument('output',type=Path)
    args=p.parse_args()
    review(args.sources,args.scan,args.output)
