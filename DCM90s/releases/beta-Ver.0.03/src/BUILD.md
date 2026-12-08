# 베타 Ver.0.03 수정 원본
이 소스는 DCM90s 베타 Ver.0.02 누적판에 적용하는 변경분입니다. Windows 사용자는 별도 빌드 없이 누적 설치 ZIP을 사용하세요.

- CampaignRules.cs를 클래스 라이브러리로 빌드합니다. Build.cs와 MergeKeyboard.cs를 Mono.Cecil 0.11 참조로 콘솔 실행 파일로 빌드합니다. 도구 인수는 베타 0.02의 각 정규 호스트 DLL, 규칙 라이브러리, 출력 파일 순입니다. Build.cs가 대상 메서드 서명을 검증하고 규칙을 병합합니다. 배포용 host-map.json은 입력 해시와 결과 SHA-256의 대응표입니다.
- AlliedYards.cs와 NimitzWings.cs는 각각 독립 클래스 라이브러리입니다. DCM 1.0.4.0, AnchorChain, HarmonyX(0Harmony), BepInEx 및 게임의 netstandard 참조를 기준으로 빌드합니다. 빌드 결과의 SHA-256은 binaries.json에 있습니다.
- GateChecks는 DCM DLL과 수정된 호스트, YardChecks는 여기에 AlliedYards DLL을 차례로 받습니다. DeckChecks는 DCM DLL과 NimitzWings DLL을 받습니다. RuntimeChecks는 DCM DLL, 호스트, AlliedYards, NimitzWings 순서로 실제 후킹과 함재기 인도 및 저장 왕복을 시험합니다. 게임 및 로더 종속 DLL이 필요합니다.
- 휴대형 Mono 검증 환경에서는 DCM_QA_PORTABLE=1로 캠페인이 사용하지 않는 Newtonsoft SQL·XML 변환기를 제외했습니다. 배포 플러그인은 게임의 Newtonsoft 설정을 변경하지 않습니다.
- install-source 폴더에 변경된 설치·내보내기 Python 파일을 제공합니다. 기본 0.02의 다른 설치 자료와 함께 사용합니다.

## 티거급 수정판

TigerStart.cs를 기존의 독립 플러그인과 같은 AnchorChain, BepInEx, HarmonyX, netstandard 참조로 빌드합니다. 출력 파일명은 DCM90s.TigerStart.dll입니다. 베타 0.03 설치기의 binaries.json이 추가 DLL의 SHA-256을 확인합니다. TigerChecks.cs 검증 실행 파일의 인수 순서는 DCM 1.0.4 DLL, 베타 0.03 호스트 DLL, 티거급 플러그인 DLL, atlantic_1972_hold_the_gap/campaign.json입니다.
