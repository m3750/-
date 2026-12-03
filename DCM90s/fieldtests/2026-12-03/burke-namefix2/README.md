# 버크 Flight I 1991 재검수

Workshop 3413868677의 보관한 본체와 변형을 원본 목록 지문으로 확인. 같은 초기형 선체 메시와 무장 26개·센서 14개 섹션명을 v4.7.2 통합본에서 확인했다.

게임 빌드 f8b0a944-adb6-4c08-bf6c-352196ebb729의 ObjectBaseLoader와 SpawnTemplateCache는 개체 번호와 ID를 공백 없는 하이픈으로 잇는다. 이전 검수에 쓰인 공백 있는 예시는 실제 입력과 달랐다. 실제 형식의 65바이트 입력은 기존 DLL에서 그대로 반환되어 실패했다. 수정 DLL은 두 호출 경로에서 61바이트를 반환했다. Harmony로 감싼 테스트 메서드에서도 기존 예외와 수정 후 정상 호출을 재현했다. 인게임 확인은 대기 중이다.

제공된 PC 점검 결과에 따라 10번 그룹 이탈리아 S-2F 비행대와 네덜란드 NH90 본체는 보관한 v4.4 지문과 일치했다. 유닛 전체 동작 검증은 별도다.

[Windows 검수 패치 2판](https://chatgpt.com/library?file_id=libfile_fde3_f-e36ad59988548191b85b389db0b47f67_a32f9317dbc48191aff4860d3a148d47&account_id=personal)

설치 ZIP SHA-256 `47ffdd47a5e381cf597de13f5d4431cbf31107d38af2f011b49e38cca139f90d`
