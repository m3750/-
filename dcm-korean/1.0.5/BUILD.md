# DCM 한글 표시 보완 2.2.18

대상은 DCM 1.0.5.0 SHA-256 `c6b7b7b112b7547baf9498688c41cdb102aa1008a3d0c2ee8421062ebd4ae30c`와 기존 한국어 HF1 DLL `1da110e1d8ca956b382ca6bf0b71108d60089b68a608ccf0fd96b8abf096f125`입니다.

1. 바닐라 모드 폴더를 준비합니다. Mono.Cecil을 참조해 ExtractViews.cs를 빌드하고, 원본 DLL 경로와 빈 출력 디렉터리를 인수로 실행해 임베디드 XAML을 뽑습니다. 기존 한글 DLL의 매니페스트 리소스 TranslationDictionary.104.xml을 추출합니다.
2. Python 3로 아래 명령을 실행합니다. 원본 캠페인 다섯 개, 기본 정보 보고 문구 46종, 편집기 HTML·JS, 이전 한국어 사전을 대조합니다. 출력은 번역에 필요한 차이와 원문 해시만 담은 TSV입니다.

```
python build_catalog.py DCM원본폴더 XAML폴더 TranslationDictionary.104.xml catalog.tsv
```

3. C# 7.2 라이브러리로 Localization.cs를 컴파일해 DCMKorean.UI105.dll을 만듭니다. 게임의 AnchorChain, BepInEx, HarmonyX(0Harmony), UnityEngine.CoreModule, netstandard를 참조하고 catalog.tsv를 동일 이름의 임베디드 리소스로 넣습니다. 원본 DCM은 재빌드하지 않습니다.
4. Verify.cs는 별도 콘솔 실행 파일입니다. 인수는 DCM DLL, 보완 DLL, 원본 editor 디렉터리, 테스트 출력 디렉터리, catalog.tsv, HF1 한국어 DLL 순서입니다. 게임 UI 참조와 Mono가 필요합니다. 시험에서는 Steam 목록과 Noesis 렌더러가 필요 없는 테스트용 게임 메뉴와 브러시·지오메트리 참조를 사용하며, HF1의 선택 및 준비 상태를 메모리에 구성합니다. HeadlessGeometry.cs는 테스트 참조에만 사용합니다. 게임 또는 워크숍 폴더에 설치하지 마세요.
5. 이 배포에 동봉한 install.py는 기존 합본 설치기를 재사용합니다. SHA-256 목록은 완성된 한글패치 폴더를 기준으로 작성합니다.
