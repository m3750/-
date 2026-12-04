# DCM90s v4.8.1 재현

설치용 ZIP은 이 폴더의 상위 디렉터리에서 `python reproduce/build_zip.py`로 다시 만들 수 있습니다. Python 3.11 이상에서 실행하세요.

배포 기준표를 다시 생성하려면 v4.8.0 검수 때 사용한 다음 입력을 한 디렉터리에 모으세요.

- `catalog.json`, `Base.zip`, `source.zip`, `test_registry.tsv` (기존 숙주 유닛 및 파일 자료)
- `world_china.json`, `builds.json` (v4.8.0 ZIP의 tools)
- `subscriptions/` 폴더에 configs/ 디렉터리가 든 구독자료 조사 ZIP 두 개

프로젝트 상위 디렉터리에서 다음을 실행하세요.

```text
python reproduce/audit.py 입력폴더
python reproduce/generate.py 입력폴더
python reproduce/build_zip.py
```

구독 원본 및 게임 DLL은 사용자 설치본을 사용합니다. 표의 ‘미확인’ 열에는 어뢰·연료탱크 등 엔진에서 탄종 분류를 확인할 수 없었던 다른 장착물도 포함됩니다.

실제 입력을 이용한 설치 및 복원 회귀 검증은 다음과 같이 실행합니다.

```text
python reproduce/verify.py 입력폴더 v4.8.0_설치본의_SeaPower.UnitUnlock.dll
```
