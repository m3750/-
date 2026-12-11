# 소스와 재검증

Python 3.11 기준입니다. Windows 설치기 및 INI 파서는 압축 최상위 install.py, ini_delta.py에 있습니다. 패키지에 포함된 DLL은 설치용이며 테스트용 컴파일 결과와 게임 DLL은 구분합니다.

- build_plugins.py는 Mono mcs 및 로컬 게임/로더 참조 DLL 5개로 오버레이를 빌드합니다. 예를 들어 python Source/build_plugins.py --refs refs --out built 를 실행합니다. 컴파일러 환경에 따라 바이트 해시가 달라질 수 있습니다. 빌드 스크립트는 같은 빌드의 동맹 조선소 DLL 해시를 발주 DLL에 포함합니다.
- create_delta.py는 DCM90s 추출 폴더와 출력 JSON 경로를 인자로 받습니다. Source/select_pools.py는 뮤즈 초안 루트, 추출 폴더, 출력 pools.tsv 경로를 받습니다. 입력 ZIP의 내용과 경로는 설치기에 필요하지 않습니다.
- test_installer.py의 네 인자는 압축을 푼 설치기 경로, INI 추출본 경로, 승인된 SeaPower.UnitUnlock.dll, DCM 1.0.5 DynamicCampaignMod.dll입니다. 테스트는 임시 게임 트리를 만들고 제거합니다.
- GateFixture.cs와 QuoteFixture.cs는 한 실행 파일로 컴파일합니다. 인자는 DCM 1.0.5 DLL, 90s DLL, Orders105 DLL, 7월 21일과 22일 세이브, AlliedYards105 DLL입니다. MinorFixture는 네이티브 DLL, 90s DLL, Captains105 DLL, 루트 dcm90_registry.tsv, minor_fees.tsv를 받습니다. Unity 및 로더 의존성이 필요합니다. Boot와 TigerFixture의 비그래픽 시험 범위는 설치안내를 확인하세요.

## HF1

test_installer.py는 선택적으로 구판 INI 루트를 더 받습니다. 각 루트의 실제 INI를 시험용 설치 폴더에 넣어 기준본과 달라지는 필드와 바이트 보존을 검사합니다. 기준본 39건, 구판 J-16 두 종류, 일부 적용, 재설치, 실제 설치 파일 보존, 보류 처리 결과는 Review/HF1_설치시험.txt에 있습니다.

audit_group_status.py는 입력 자료 루트, dcm90_registry.tsv, 기존 Review/함급_212그룹.csv와 새 CSV 경로를 인자로 받습니다. package_hf1.py는 설치기 루트, 구판 0.03 ZIP, 구판 0.04 ZIP, 결과 폴더를 받습니다. 패키지에 넣어야 할 파일이 변경되면 package_hashes.json을 다시 생성한 후 설치 시험을 실행합니다.
