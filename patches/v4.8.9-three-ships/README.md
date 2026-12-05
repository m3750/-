# DCM90s 4.8.9 소련 함선 3종

프로젝트 1293, 카라급 아조프, 프로젝트 23560 리더급의 2026-12-05 수집본을 사용한다. 원본 파일 189개는 source_hashes.tsv와 대조할 수 있다. 함선별 캠페인 정책과 한글 함명은 roster.json에 있다. Windows 설치 순서와 출처는 installer/사용법.txt에 있다.

## 빌드

Python 3와 Pillow로 빌드한다. ExtendRoster.cs는 .NET Framework용 C# 컴파일러로 Mono.Cecil.dll을 참조해 ExtendRoster.exe로 컴파일한다. 컬렉터 결과 ZIP과 이전 NavalPair Windows 설치기의 내장 Python을 사용한다.

```
csc /reference:Mono.Cecil.dll /out:ExtendRoster.exe ExtendRoster.cs
python package.py COLLECTION.zip DCM90s_NavalPair_Patch_KO.zip ExtendRoster.exe Mono.Cecil.dll DCM90s_4.8.9_ThreeShips_KO.zip
```

## 검증

2026-12-05 배포 ZIP의 SHA-256은 `1463a092b7a69ac1b13f8fb6bb989cf197e38b9edb9d57527cf6f2547057dff0`이다. 배포용 ZIP에서 직접 푼 파일을 사용했다. 설치기가 기존 캠페인 모듈의 자료구조를 확인한 뒤 함선 3개를 등록한다. 등록표의 함선 및 변형 파일 해시와 실제 로더의 LegacyRegistry.Load 결과를 함께 확인했다. 시험한 DCM104 캠페인 모듈의 SHA-256은 `d92de785e5ec3f02e426a3ae5bb114663b5baf6bb3b8e7a50f7b67573ad7e26c`이다.

| 함급 | 기준 연도 | 상태 | 캠페인 상한 | 1972 기본 연구비 | 1985 기본 연구비 |
|---|---:|---|---:|---:|---:|
| 아조프 | 1975 | 실전형의 개장함 | 1 | 14 | 5 |
| 프로젝트 1293 | 1988 | 계획함 | 1 | 44 | 17 |
| 리더급 | 2035 | 미래 계획함 | 1 | 45 | 45 |

수집 시 실사용 등록표 및 이전 DCM90s 한글/영문 사전을 넣은 시험 폴더에서 처음 설치 시 182개 파일을 적용했다. 점검·재설치에서는 추가 변경 0개였다. 사용자 수정 파일과 충돌했을 때 복원을 중단하고 원래 파일을 되돌려놓은 뒤 모든 파일의 설치 전 해시를 복구했다. Windows 게임 클라이언트에서 미션 배치, 모델 렌더링, 연구 완료 및 발주, 전투 재생은 별도의 플레이 확인 사항이다.

```
csc /out:CheckRoster.exe CheckRoster.cs
python verify.py EXTRACTED_KIT original/SeaPower.UnitUnlock.dll ORIGINAL_ROSTER_ARCHIVE.zip ORIGINAL_MOD_DIR CheckRoster.exe
```

verify.py는 마지막 인수를 주면 Windows에서는 검증 프로그램을 직접 실행하고 다른 환경에서는 Mono로 실제 캠페인 등록 모듈을 호출한다. 게임용 참조 어셈블리는 해당 테스트의 Mono 탐색 경로에 두어야 한다.

## Windows 설치기 호환성 수정

기존 ExtendRoster.exe가 String.Split(char, StringSplitOptions)를 호출해 Windows에서 캠페인 모듈 검사 중 중단되는 문제를 수정했다. 탭 한 글자를 포함한 char 배열과 StringSplitOptions.None을 전달해 비어 있는 열도 유지한다.

해당 단일 문자 오버로드를 제공하지 않는 시험 런타임에서 기존 배포본의 오류를 재현하고, 같은 환경에서 수정 ZIP의 설치·반복 적용·복원을 검증했다. 기존 ZIP과 수정 ZIP 53개 항목의 내용을 비교했으며 교체한 파일은 tools/ExtendRoster.exe 하나다. Windows PC에서의 실행 확인은 별도로 남아 있다.
