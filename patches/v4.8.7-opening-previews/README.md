# DCM90s 4.8.7 오프닝과 미리보기

사용자는 ZIP을 풀고 게임을 종료한 상태에서 01_Install.cmd를 실행합니다. Windows용 Python과 Pillow가 포함됩니다.

## 오프닝

기존 캠페인의 재생 세션에서 두 번째 키 입력을 요구하던 조건을 변경했습니다. 재생 직후 0.3초가 지나면 새 키 입력 한 번으로 진행합니다. Noesis 키 이벤트, Unity 기본 입력과 새 입력 시스템의 키보드 상태를 처리합니다. 영상 종료, 시간 초과와 캠페인 시작 콜백은 해당 버전의 원래 구현을 사용합니다. 이전 버전의 모드 DLL 20종에 각각 대응하는 바이트 패치를 입력 및 출력 SHA-256으로 검증합니다.

## 미리보기

조선소에 쓰이는 등록 ID와 원본 ID를 함께 검사합니다. 기존 그림, 창작마당의 전용 그림, 이전 패치의 그림, 이름과 함급이 확인된 같은 형식, 동일한 모델과 재질을 사용하는 등록 항목 순으로 후보를 검사합니다. 이전 생성기의 단일 메시 색상, 빈 PNG, 깨진 파일을 판독하며, 과도한 투명 여백이 있는 원본은 가장자리를 정리합니다. 별도로 확보한 사진은 tools/credits.txt에 출처와 라이선스를 기록했습니다.

## 검증과 빌드

1. source/catalogue.py로 4.8.0 이미지, 4.8.2 자료, 4.8.5 원본을 합칩니다. source/photos.py로 추가 사진을 준비합니다.
2. source/Opening.cs와 source/ModernKeyboard.cs를 프로젝트의 Mono.Cecil로 함께 컴파일합니다. source/build_hosts.py에 이전 모드 호스트들과 Unity 참조 어셈블리를 전달하면 해시별 패치를 생성합니다.
3. source/package.py는 프로젝트 폴더, 4.8.0 런타임 ZIP, 출력 ZIP을 인수로 받습니다.
4. source/verify_profiles.py에 기존 SeaPower.UnitUnlock.dll 경로를 전달하면 스크린샷 17개 선택 항목과 관련 5개 항목, 정상 원본 보존, 재설치와 복원을 검사합니다.
5. source/VerifyOpening.cs는 패치 호스트에서 입력 메서드를 뽑아 Unity 네이티브 이벤트만 모의 입력으로 바꿔 테스트합니다. source/VerifyModern.cs는 FakeUnity.cs를 Unity.InputSystem.dll로 빌드하여 새 입력 시스템 연결과 키 상태 변화를 확인합니다.

실게임 영상 재생과 그래픽 출력은 사용자 Windows 설치에서 최종 확인이 필요합니다. 02_Check.cmd의 CSV에는 ID별 검사 상태와 사용한 이미지가 들어 있습니다.
