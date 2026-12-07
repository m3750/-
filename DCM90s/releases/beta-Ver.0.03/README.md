# DCM90s 베타 Ver.0.03

[Windows용 누적 패치 ZIP](https://chatgpt.com/library?file_id=libfile_fde3_f-05aa7e2891d481918e22b2faaccf817f_a32f9317dbc48191aff4860d3a148d47&account_id=personal) · [수정 원본 ZIP](./DCM90s_Beta_Ver.0.03_Source.zip) · [설치 안내](./src/사용법.txt) · [검증 기록](./src/검증.txt)

기존 DCM90s 설치용 누적 시험판이며 0.01·0.02 수정을 포함합니다. Windows에서는 ZIP을 풀고 `01_Install.cmd`를 실행합니다.

## 수정 원본

[src](./src)에 이번 버전의 C# 원본, Python 설치·점검·내보내기 코드, 헬기 명칭과 함체 재질 대응표가 있습니다. [빌드 안내](./src/BUILD.md)에서 파일별 용도와 검증 방법을 확인할 수 있습니다.

## 설치 파일 복원

이 폴더의 [restore_release.py](./restore_release.py)와 [delta.zip](./delta.zip)을 같은 위치에 두고, 보관 중인 **0.02 누적 설치 ZIP**을 풉니다. 첫 번째 인수에는 0.02의 `01_Install.cmd`가 있는 폴더를, 두 번째 인수에는 새로 만들 0.03 출력 폴더 경로를 지정합니다. Python 3과 Git이 필요합니다.

```text
python restore_release.py "DCM90s_Beta_0.02" "DCM90s_Beta_0.03"
```

복원 스크립트가 0.03 설치 파일 1,739개의 SHA-256을 대조합니다. 이 절차로 배포 ZIP을 풀었을 때와 같은 파일을 복원하는 것을 확인했습니다.

| 보관 파일 | SHA-256 |
|---|---|
| Windows용 누적 패치 ZIP | `d7656023fc0146b9635d7658fc9ad2c0597382055c5390e2ff6c9d5330033a3d` |
| 수정 원본 ZIP | `f14f5196d2953e7fe11b3764e3913d6504320058c49e5f8ca13fc9d21ad03502` |
