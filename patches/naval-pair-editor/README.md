# DCM90s 미션 에디터 통합 패치

설치 방법은 사용법.txt에 있습니다. 빌드에는 Python 3.11+, Pillow, 기존 두 함급의 검증된 원본 ZIP, 프로젝트의 v4.8.0 Windows용 런타임 패키지를 사용합니다.

```sh
python build_patch.py ../../audits/workshop-naval-pair/build.py 3841538558.zip 3374378804.zip DCM90s_v4.8.0_WorldBalance_Playtest.zip DCM90s_NavalPair_Patch_KO.zip
python verify_release.py DCM90s_NavalPair_Patch_KO.zip PATH_TO_EXISTING_DCM90S_TABLES dcm90_registry.tsv --cases cases.tsv
```

확인한 게임 빌드의 UnitMetadataProvider.GetIniNames는 vessels 폴더의 INI 이름과 현재 언어의 vessel_names 섹션 이름을 대조합니다. 이 패치는 두 폴더에 대응하는 데이터를 설치합니다. 한국어와 영어 대체 언어 모두 각 함급과 함번을 검색할 수 있습니다. 패키지에는 캠페인 명단 변경이 없습니다.

프로젝트에 보관된 한국어ㆍ영어 테이블과 설치본 등록표 사본으로 패치 설치, 검색용 이름 및 연도 조건, 재설치, 복원과 파일 충돌 처리를 검증했습니다. SearchCheck.cs는 제공받은 Seapower-Scripts.dll의 실제 MatchesTextSearch 메서드에 검사 데이터 116행(한ㆍ영 각 58척)을 대입합니다. 함급ㆍ함번 검색 232건이 통과했습니다. Windows 게임 UI와 전투 장면은 이 확인에 포함되지 않습니다.

배포본 SHA-256 `9ab860eda68684f198df1280350a10ad00e136f763b5cab08b0fd73782e88065`
