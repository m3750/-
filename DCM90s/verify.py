"""Verify the committed DCM90s backup. --restore DIR also rebuilds ordinary ZIPs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import zipfile

def sha(path):
    value=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            value.update(chunk)
    return value.hexdigest()

def check(root,restore):
    state=json.loads((root/'checkpoint.json').read_bytes())
    if restore is not None:restore.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=restore) as tmp:
        for record in state['archives']:
            rebuilt=Path(tmp)/record['name']
            with rebuilt.open('xb') as out:
                for part in record['files']:
                    source=root/part['path']
                    if source.stat().st_size!=part['bytes'] or sha(source)!=part['sha256']:
                        raise ValueError('파일 조각 확인 실패 / '+part['path'])
                    with source.open('rb') as stream:
                        for chunk in iter(lambda:stream.read(1024*1024),b''):out.write(chunk)
            if rebuilt.stat().st_size!=record['bytes'] or sha(rebuilt)!=record['sha256']:
                raise ValueError('완성 파일 지문 불일치 / '+record['name'])
            with zipfile.ZipFile(rebuilt) as archive:
                members=json.loads(archive.read('sha256.json'))
                if len(set(archive.namelist()))!=len(archive.namelist()) or set(members)!=set(archive.namelist())-{'sha256.json'}:
                    raise ValueError('ZIP 구성 목록 불일치')
                for k,v in members.items():
                    if hashlib.sha256(archive.read(k)).hexdigest()!=v:raise ValueError('내부 파일 지문 불일치 / '+k)
                if record['kind']=='group_checkpoint':
                    resume=json.loads(archive.read('resume.json'))
                    for key in ('master_sha256','checked_through','next_ordinal','next_id'):
                        if resume[key]!=state[key]:raise ValueError('진행 정보 불일치 / '+key)
            if restore is not None:
                target=restore/record['name']
                if target.exists():
                    if sha(target)!=record['sha256']:raise ValueError('같은 이름의 다른 파일이 있습니다 / '+str(target))
                else:os.link(rebuilt,target)
            print('확인 완료',record['name'],record['sha256'])
    print('누적',state['checked_through'],'다음 순번',state['next_ordinal'],state['next_id'])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restore',type=Path,help='검증 후 분할 ZIP을 이 폴더에 복원')
    args=parser.parse_args()
    try:check(Path(__file__).resolve().parent,args.restore)
    except (OSError,ValueError,KeyError,zipfile.BadZipFile) as e:parser.exit(1,str(e)+'\n')
