# DCM90s 공동 번역 4.8.3 빌드

재현 입력은 DCM 1.0.4 DynamicCampaignMod.dll, DCM 한글패치 2.2.16의 SONSSAM_DCM_Korean.dll, 4.8.2의 SeaPower.UnitUnlock.dll 빌드 5종이다. 사용자 PC 로그와 워크숍 원본은 배포물에 포함시키지 않는다.

1. DCM_BUILD_ENV에 Mono 실행 배열 MR, mcs 컴파일 배열 CS, Mono.Cecil.dll과 0Harmony.dll이 있는 DEP102, 실행 의존성 MONO_PATH를 준비하는 Bash 파일을 지정한다. System.dll과 System.Core.dll을 참조하는 C# 7.2 컴파일러를 사용한다.
2. 원본 파일·입력 폴더의 절대경로를 DCM104_DLL, DCM216_DLL, DCM482_HOSTS에 지정한 뒤 bash src/build.sh를 실행한다. 빌드된 DLL과 생성 사전은 work 아래, 6개의 설치 차분과 SHA-256 목록은 pack/tools 아래에 기록된다.
3. DCM216_ZIP에 한글패치 2.2.16 배포 ZIP을 지정하고 bash qa/check.sh를 실행한다. 실제 게임과 한글패치 어셈블리를 함께 로드해 패치된 중간 코드와 최종 문자열을 확인한다.
4. python3 src/package.py pack DCM90s_v4.8.3_JointKorean_Playtest.zip으로 Windows용 ZIP을 생성하고 내용을 다시 읽어 검증한다.
