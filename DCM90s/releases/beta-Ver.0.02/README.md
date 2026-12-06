# DCM90s 베타 Ver.0.02

베타 Ver.0.01에 설치하는 전투 결과 패치입니다. Windows 사용자는 배포 ZIP을 풀고 01_Install.cmd를 실행하세요. 수동 설치 경로와 적용 확인 방법은 ZIP의 설치안내.txt에 있습니다.

DCM 1.0.4.0에서는 전투 종료 보고를 만들 때 빈 교전 그룹 목록에서 첫 항목을 조회해 결산이 중단될 수 있습니다. 이 패치는 Anchor Chain 진입점을 통해 해당 보고 함수에 Harmony 접두 패치를 설치합니다. 그룹이 비었으면 한국어 종료 문구를 반환합니다. 그룹이 남아 있으면 DCM의 원래 보고 함수를 실행합니다. 게임 원본과 세이브는 배포 ZIP에 포함하지 않습니다.

## 재현과 검증

DCM 빌드 SHA-256은 b816459dba7fb76b56460006aeabd4e5cce0fe930f8025a72b040af039d07c25입니다. Mono에서 같은 DLL을 로드한 뒤 0·1·2개 그룹, 조기 종료 여부, 아군 위임 여부를 조합한 12개 사례를 등록 전후에 실행했습니다. 그룹이 0개인 4건은 원본 예외를 재현한 뒤 패치에서 통과했습니다. 나머지 8건은 결과 문자열이 원본과 일치했습니다.

Regression.cs의 결산 검증은 테스트 실행 중에만 기록된 빈 교전 그룹 판정을 주입합니다. 실제 DCM의 Settle 함수에서 아군 2척, 적군 2척, 양측 각 1척 격침 입력을 각각 결산하고 전달되는 유닛 ID 집합을 비교합니다. 테스트용 패치는 배포 DLL에 포함되지 않습니다. Windows 게임 클라이언트에서 캠페인 저장과 재로딩은 별도 실기 확인 항목입니다.

## 소스와 패키징

kit 폴더에 Windows 설치기와 배포 DLL이 있습니다. src/BattleResultFix.cs를 Mono C# 컴파일러로 라이브러리로 빌드할 때 게임 환경의 AnchorChain.dll, 0Harmony.dll, BepInEx.dll, netstandard.dll, UnityEngine.CoreModule.dll을 참조합니다. 빌드 결과는 kit/DCM_UnitUnlock_Kotlin/DCM90s.BattleResultFix.dll에 둡니다. 회귀검증 실행 파일은 qa/Regression.cs를 이 DLL과 AnchorChain, Harmony 등의 참조로 빌드합니다. 검증용 DynamicCampaignMod.dll을 실행 폴더에 두고 그 폴더에서 실행하세요.

python qa/package.py 명령은 새 DLL의 지문을 설치기에 기록하고 output 폴더에 ZIP을 생성합니다. 새 설치와 재설치, 교체 설치, 잘못된 경로와 손상된 배포 파일을 확인합니다.
