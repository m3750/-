# 빌드와 검증

배포 DLL은 OrderGate04.cs와 Quotes.cs 두 파일만 컴파일한다. C# 7.2 또는 호환 버전의 컴파일러에서 라이브러리 출력을 선택하고, 게임의 AnchorChain, BepInEx, HarmonyX의 0Harmony, UnityEngine.CoreModule, netstandard 및 호환 System/System.Core를 참조한다. 출력 어셈블리 이름은 DCM90s.OrderGate04.dll이다. 설치기에 기록한 SHA-256은 배포한 바이너리 전용이므로 재빌드 배포 시에는 실측 해시로 갱신한다.

GateFixture.cs와 QuoteFixture.cs는 같은 콘솔 실행 파일로 빌드한다. 인수 순서는 네이티브 DLL, 대상 호스트 DLL, 오버레이 DLL, 7월 21일 00:42 캠페인 JSON, 22일 00:00 캠페인 JSON, 선택적으로 0.03 AlliedYards DLL이다. 두 호스트는 각기 별도 프로세스에서 시험한다. 게임 런타임 참조가 필요하다. 견적 시험은 원본 AlliedYards 초기화 후 실제 게임의 조달·인도 메서드를 호출한다.

SaveCheck.cs는 별도 콘솔 프로그램이다. 같은 세 DLL, 1972 NATO 캠페인 정의 JSON, 두 자동저장 JSON을 순서대로 받는다. 네이티브 세이브 역직렬화와 완료 원장 복원에는 Newtonsoft.Json이 필요하다. NoesisFixture.cs는 그래픽 런타임 없는 검증 머신에서만 사용하는 도구다. Mono.Cecil로 시험용 Noesis.NoesisGUI.dll 복사본에서 색상 브러시 생성자를 생략한다. 이 참조용 복사본을 게임에 설치하지 않는다.

CSV를 다시 검산하려면 Python 3에서 아래 명령을 실행한다. 첫 번째 경로는 사용자가 첨부한 ZIP을 푼 디렉터리로 지정한다.

```
python audit_balance.py 원본CSV폴더 검토결과.csv
```
