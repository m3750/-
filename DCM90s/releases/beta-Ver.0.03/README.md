# DCM90s 베타 Ver.0.03 · 티거급 수정판

[Windows용 누적 패치 ZIP](https://chatgpt.com/library?file_id=libfile_fde3_f-05aa7e2891d481918e22b2faaccf817f_a32f9317dbc48191aff4860d3a148d47&account_id=personal) · [수정 원본 ZIP](./DCM90s_Beta_Ver.0.03_Source.zip) · [설치 안내](./src/사용법.txt) · [검증 기록](./src/검증.txt)

기존 DCM90s 설치용 누적 시험판이며 0.01·0.02 수정을 포함합니다. Windows에서는 ZIP을 풀고 `01_Install.cmd`를 실행합니다.

1972년 NATO 대서양 캠페인에서 서독 함장은 첫 편성부터 티거급 조기 도입을 선택할 수 있습니다. 서독의 시작 목록에서 알반드급을 교체하며, 티거급 연구 없이 생산을 요청할 수 있습니다. 편성 예산은 정상 차감됩니다. 기존 0.03 설치자도 같은 설치 파일을 사용합니다.

## 수정 원본

[src](./src)에 이번 버전의 C# 원본, Python 설치·점검·내보내기 코드, 헬기 명칭과 함체 재질 대응표가 있습니다. [빌드 안내](./src/BUILD.md)에서 파일별 용도와 검증 방법을 확인할 수 있습니다.

## 설치 파일 복원

이 폴더의 [restore_release.py](./restore_release.py)와 [delta.zip](./delta.zip)을 같은 위치에 두고, 보관 중인 **0.02 누적 설치 ZIP**을 풉니다. 첫 번째 인수에는 0.02의 `01_Install.cmd`가 있는 폴더를, 두 번째 인수에는 새로 만들 0.03 출력 폴더 경로를 지정합니다. Python 3과 Git이 필요합니다.

```text
python restore_release.py "DCM90s_Beta_0.02" "DCM90s_Beta_0.03"
```

복원 스크립트가 0.03 설치 파일 1,742개의 SHA-256을 대조합니다. 이 절차로 배포 ZIP을 풀었을 때와 같은 파일을 복원하는 것을 확인했습니다.

| 보관 파일 | SHA-256 |
|---|---|
| Windows용 누적 패치 ZIP | `efb63507c1aec7587f20e63724576d694c160f3901e7aa24ee28d2f36f5735b0` |
| 수정 원본 ZIP | `ca36c322aa8765d077abc8b4215c6d25ca8e8e54d3be42fdcf4ac1342552e4eb` |
