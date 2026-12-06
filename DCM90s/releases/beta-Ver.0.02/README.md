# DCM90s 베타 Ver.0.02 누적패치

설치 파일은 [DCM90s 베타 Ver.0.02 누적패치 ZIP](https://chatgpt.com/library?file_id=libfile_fde3_f-0a9591a28d448191ade9d2e67802fdce_a32f9317dbc48191aff4860d3a148d47&account_id=personal)입니다. 이전 배포 링크도 이 누적판을 가리킵니다.

기존 DCM90s 모음집 이용자는 베타 Ver.0.01을 건너뛰어도 됩니다. Steam에서 게임을 종료하고 ZIP을 게임 폴더 밖에 푼 뒤 01_Install.cmd를 실행하세요. 02_Check.cmd로 남은 변경이 0개인지 확인할 수 있습니다. 설치에 쓰는 Windows Python은 동봉되어 있습니다. 처음 DCM90s를 설치하는 이용자에게는 04_Export_Full_KO.cmd로 만든 90s 전체본과 한글패치 전체본을 배포합니다.

베타 Ver.0.01의 한글패치, 유닛, 연구 계보, 미리보기, 오프닝 입력 수정 및 설치기를 포함합니다. Ver.0.02는 교전 그룹이 비었을 때 DCM 1.0.4가 전투 결과 보고를 만들다가 손실 집계를 캠페인으로 전달하지 못하던 문제를 수정합니다. 두 버전을 같은 설치 작업으로 적용합니다. 베타 Ver.0.01을 먼저 설치한 PC는 설치 기록을 재사용합니다. 구형 배포본에 포함된 051C 후보 목록의 예전 지문 두 줄도 실물 파일이 확인된 버전과 일치하면 갱신합니다.

## 빌드 자료

기준 입력은 [기존 베타 Ver.0.01 누적 배포본](https://chatgpt.com/library?file_id=libfile_fde3_f-0b244405d314819188f87e7e4d64af3b_a32f9317dbc48191aff4860d3a148d47&account_id=personal)과 kit/DCM_UnitUnlock_Kotlin/DCM90s.BattleResultFix.dll입니다. cumulative/build.py에 입력 SHA-256이 기록되어 있습니다. 배포용 누적 ZIP은 약 230 MB이며 설치용 링크에서 받습니다. 기존 단독 수정본은 archive에 보관합니다.

```text
python cumulative/build.py <0.01 누적 ZIP> kit/DCM_UnitUnlock_Kotlin/DCM90s.BattleResultFix.dll <출력 폴더>
python cumulative/test_cumulative.py <베타 이전의 테스트용 DCM_UnitUnlock_Kotlin 폴더> <0.01 누적 ZIP> <0.02 누적 ZIP> <임시 폴더>
```

앞으로 배포하는 베타 업데이트는 이전 베타 수정과 한글패치를 누적합니다. 배포 전에 지원 범위에 속하는 베타 미설치본의 직접 설치와 직전 베타에서의 업데이트를 모두 확인합니다.
