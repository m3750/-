"""Compare the 13 files flagged in groups 14–16. No writes inside game folders."""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path


def safe_path(root, relative):
    path=(root/relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('폴더 밖의 경로 '+relative)
    return path


def fingerprint(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while chunk:=f.read(1024*1024):
            h.update(chunk)
    return h.hexdigest()


def inspect(path):
    if not path.is_file():
        return '없음',''
    h=fingerprint(path)
    if path.suffix.lower()=='.png':
        with path.open('rb') as f:
            sig=f.read(8)
        return ('PNG 서명 확인' if sig==b'\x89PNG\r\n\x1a\n' else 'PNG 서명 불일치'),h
    return '파일 있음',h


def check(rows, mod, workshop):
    for r in rows:
        target=safe_path(mod,r['path'])
        status,h=inspect(target)
        if h and r['versions']:
            status=r['versions'].get(h,'수록된 보관 판본과 다른 파일')
        provider_results=[]
        if workshop:
            for supplier,relative in r['sources']:
                file=safe_path(workshop,supplier+'/'+relative)
                state,source_h=inspect(file)
                match=' · 설치본과 지문 일치' if source_h and source_h==h else ''
                provider_results.append(supplier+' '+state+' '+source_h+match)
        yield [r['ordinal'],r['unit'],r['path'],r['previous'],status,h,' | '.join(provider_results)]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mod',type=Path,help='dcm90_registry.tsv가 있는 통합 모드 폴더')
    parser.add_argument('--workshop',type=Path,help='선택 사항. Steam 워크숍의 1286220 폴더')
    parser.add_argument('--out',type=Path,help='새 CSV 파일. 생략하면 화면에 출력')
    args=parser.parse_args()
    if not (args.mod/'dcm90_registry.tsv').is_file():
        parser.error('통합 모드 폴더에서 dcm90_registry.tsv를 찾을 수 없습니다.')
    if args.workshop and not args.workshop.is_dir():
        parser.error('워크숍 폴더를 찾을 수 없습니다.')
    if args.out and any(args.out.resolve().is_relative_to(root.resolve()) for root in (args.mod,args.workshop) if root):
        parser.error('보고서는 모드 또는 워크숍 폴더 밖에 저장해 주세요.')
    rows=json.loads(Path(__file__).with_name('pc_targets.json').read_bytes())
    results=list(check(rows,args.mod,args.workshop))
    file=args.out.open('x',newline='',encoding='utf-8-sig') if args.out else sys.stdout
    try:
        writer=csv.writer(file)
        writer.writerow(['순번','유닛ID','설치 상대경로','이전 검사','현재 판정','현재 SHA-256','공급 파일 대조'])
        writer.writerows(results)
    finally:
        if args.out:file.close()


if __name__=='__main__':
    main()
