# UI105 2.2.19 표시 연결 보완

DCM 1.0.5 대상. 2.2.19 기존 자동설치판에서 표시 DLL과 사전 DLL의 해시를 확인한다. 표시 DLL 원본은 8ca2bf4647e089cd44d12d7946d96fa67c2475e2fcd3639d4d4f1526dc3c42a8, 사전 본체는 a11705bd448b64cc3829ac7252fc5e13a72f6b00be124cbd1294e24142f0cff4다.

1. 기존 표시 DLL에서 manifest resource 두 개를 바이트 그대로 original/catalog.tsv와 original/bindings.tsv로 추출한다. 아래 extract.cs로 기존/신규 DLL을 같은 방식으로 확인할 수 있다.
2. 이 디렉터리에서 다음 명령으로 합친다.

```
python merge_revival.py original/bindings.tsv inputs bindings.tsv
```

3. 상위 디렉터리 BUILD.md에 지정된 원본 게임 참조와 C# 7.2 컴파일러를 사용한다. 입력은 상위 디렉터리의 Localization.cs, 이 폴더의 DisplayBindings.cs와 Revival.cs다. resources 인자는 다음 세 개이며 출력 이름은 DCMKorean.UI105.dll이다.

```
-resource:original/catalog.tsv,catalog.tsv
-resource:bindings.tsv,bindings.tsv
-resource:inputs/story_additions.tsv,story.tsv
```

4. 재추출한 결과에 대해 다음 검사를 실행한다.

```
python tests/audit_resources.py original extracted inputs DCMKorean.UI105.dll SONSSAM_DCM_Korean.dll
```

5. 상위 디렉터리의 Verify.cs, 이 폴더의 tests/VerifyDisplay.cs 및 tests/VerifyRevival.cs를 함께 컴파일한다. 상위 BUILD.md의 6개 인수에 inputs/story_additions.tsv를 일곱 번째로 추가한다. 기본 실행 뒤 --muse를 마지막에 붙여 다시 실행한다. 검사 도구와 게임 참조 파일은 게임에 설치하지 않는다.
