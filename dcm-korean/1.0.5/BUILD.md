# DCM 1.0.5 한글 표시 모듈 2.2.19

대상 DynamicCampaignMod.dll의 SHA-256은 `c6b7b7b112b7547baf9498688c41cdb102aa1008a3d0c2ee8421062ebd4ae30c`입니다. 입력 SONSSAM_DCM_Korean.dll의 SHA-256은 `a11705bd448b64cc3829ac7252fc5e13a72f6b00be124cbd1294e24142f0cff4`입니다.

## 다시 빌드하기

1. 원본 워크숍 폴더와 뮤즈 한글 DLL을 준비합니다. 아래 예시에서 현재 폴더는 Source입니다. `work`는 비어 있는 작업용 폴더입니다.
2. Mono.Cecil 참조로 ReadInputs.cs를 콘솔 프로그램으로 컴파일한 뒤 `ReadInputs.exe 원본/DynamicCampaignMod.dll 한글/SONSSAM_DCM_Korean.dll work`를 실행합니다. 각 어셈블리의 리소스 목록에서 XAML·사전을 읽고, 원본 코드의 문자열을 메서드별로 기록합니다.
3. 다음 명령으로 리소스 두 개를 만듭니다.

```
python build_catalog.py 원본 work work/TranslationDictionary.104.xml work/catalog.tsv
python build_bindings.py work/TranslationDictionary.104.xml work/literals.tsv work/bindings.tsv
```

4. C# 7.2로 Localization.cs와 DisplayBindings.cs를 함께 컴파일합니다. 출력은 DCMKorean.UI105.dll입니다. 게임의 netstandard, AnchorChain, BepInEx, HarmonyX(0Harmony), UnityEngine.CoreModule을 참조합니다. 컴파일러에 `-resource:work/catalog.tsv,catalog.tsv`와 `-resource:work/bindings.tsv,bindings.tsv`를 지정합니다. 표시 모듈은 확인한 DCM과 한글 DLL의 조합에서 작동합니다.
5. 배포 폴더의 DCM한글패치에 빌드 결과와 입력 한글 DLL을 놓습니다. PACKAGE_MANIFEST.json·payload.sha256.json은 패키징 스크립트에서 완성된 파일을 대상으로 기록합니다. 설치 스크립트의 상대 경로 기준은 install.py가 놓인 폴더입니다.

## 검증 환경

Verify.cs와 VerifyDisplay.cs를 함께 콘솔 프로그램으로 컴파일하고 HarmonyX와 BepInEx를 참조합니다. 인수 순서는 DCM DLL, 표시 DLL, 원본 editor 폴더, 비어 있는 테스트 출력 폴더, catalog.tsv, 뮤즈 DLL입니다. 마지막에 `--muse`를 추가하면 원본의 메뉴 패치를 등록하고 뮤즈의 실제 호환 모듈 초기화와 함께 실행합니다.

Mono 런타임, 게임 참조와 Newtonsoft.Json 13이 필요합니다. 테스트용 Seapower-Scripts는 Steam과 렌더러 초기화를 생략한 메뉴 참조입니다. HeadlessGeometry.cs로 테스트용 Noesis 참조의 Geometry.Parse를 대체하고, 테스트 시작 시 브러시 생성도 생략합니다. 저장소·초상화 서비스는 빈 테스트 객체를 사용합니다. 테스트 참조 파일들은 게임 설치 대상에 들어가지 않습니다.

원본 1972 대서양 캠페인으로 난이도 ID, 카드, 계급·함대·기지·전선 수를 확인합니다. 조선소는 원본 섹터 지도와 테스트 지휘 계통으로 도착지 판정 6종을 실행합니다. UI 문자열 위치, 서식 인자, 항구 이름, 캠페인 5개의 메뉴·소개, 사용자 캠페인, 편집기·정보 보고·기존 화면도 검사합니다. 게임의 그래픽 출력과 세이브 로드는 Windows 현장 점검 대상입니다.
