# Computer Use 실행 지침

## 경로 선택

현재 호스트의 직접 도구와 지연 로드 도구를 모두 확인한다. ALL_TOOLS에 표시되지 않는 mcp__cua_repl.js가 있을 수 있다. 도구 내부에서 다른 도구 이름을 호출하지 않는다. 호스트가 지정한 API와 확인 정책을 먼저 따른다. 도구가 없으면 부족한 연결을 구체적으로 알린다. 브라우저를 열지 못한 경우 직접 열 수 있는 링크를 같이 준다. 명령 셸, 실행 대화상자, 키보드 매크로 등으로 권한이나 차단을 우회하지 않는다.

## 빠른 관찰

- 한 번 열어 달라는 요청은 초기 탭의 주소·제목·고유 요소가 일치하면 끝낸다. 정보가 충분하면 별도 조회, CLI 점검과 스크린샷을 생략한다. 이전에 중단된 요청은 이어서 실행하지 않는다.
- 긴 목록을 읽을 때는 한 번만 상태를 받고 필요한 행만 출력한다. CUA에서 지원하는 경우 var ax = await navTab.getAXState({emit:false,disableDiffing:true})를 사용한다. Windows 전용 호스트에서는 최신 state.accessibility.tree를 사용한다. 개인정보가 섞인 원문은 출력하거나 저장하지 않는다.
- 짧은 작업은 호스트에서 필요한 항목만 추린다. 여러 쪽을 비교하면 [도우미](../scripts/computer74.mjs)의 skyBrief 정의를 한 번 사용한다. skyBrief(ax,"웨이페어러")는 최대 여섯 줄, 640자까지 돌려준다. next가 null이 아니면 같은 문자열과 next를 세 번째 인수로 사용한다. skipped는 너무 긴 행 수다. 누락된 가격·배송비·옵션은 상세 화면에서 확인한다. 링크 축약과 일부 마스킹은 개인정보 제거를 보장하지 않는다.
- 축약한 링크로 이동하거나 축약 결과를 클릭 근거로 쓰지 않는다. 조작 전에는 원래 대상의 고유성·포커스·작업 범위를 확인한다. 화면 변경, 사용자 개입, 다른 턴 또는 대기 후에는 기존 상태를 폐기한다. 모호한 경우 더 자세한 상태를 읽는다. 결제 금지 등 사용자가 정한 제한은 끝까지 유지한다.

## Chrome과 웹

- Chrome에서 네이버를 열라는 요청이면 새 CUA 세션의 첫 셀에서 아래 호출 하나만 한다. 별도로 로컬 CLI를 호출하거나 빈 탭을 먼저 만들지 않는다. 이미 이 작업을 위해 연 빈 탭이면 지원되는 goto를 쓴다. 다른 작업의 탭을 덮어쓰지 않는다.

```js
var navTab = await cua.createBrowserTab("chrome", "https://www.naver.com/", {sessionName:"🌐 네이버"})
```

- “CHROME 열어”만 있으면 chrome의 URL 인자를 undefined로 두어 새 탭을 열고 생성한 탭 ID를 유지한다. “네이버 열어”가 이어지면 위의 주소로 같은 빈 탭을 이동한다. Chrome 요청을 다른 브라우저로 바꾸지 않는다. 브라우저 미지정이면 대화에서 정해진 브라우저를 쓰고, 없으면 먼저 cua.getBrowser({url}) 한 번으로 선택한 다음 browserId를 쓴다.
- 반환된 설명과 초기 상태를 읽는다. 해당 탭의 주소와 페이지 고유 요소(네이버 로고와 검색창 등)를 확인한다. 필요할 때만 (await cua.listTabs({browser:"chrome",emit:false})).find(t=>t.id===navTab.id) 로 이 탭 정보만 확인한다. 로그인·오류·로딩 화면과 실제 결과를 구분한다. 브라우저 연결 오류를 사이트 오류로 단정하지 않는다.
- 검색·필터·폼·메뉴·페이지 이동은 최신 접근성 요소를 사용한다. DOM 전용 탭은 해당 탭 문서의 역할·이름 기반 locator를 쓴다. 다음 동작은 최신 getAXState() 또는 DOM 관찰과 표시된 결과로 정한다. 단순 열기에는 검색어나 다른 동작을 추가하지 않는다.
- 사용자가 열어 달라고 한 웹페이지 자체가 결과이면 실제 목적지 확인 뒤 지원되는 await navTab.markDeliverable()을 호출한다. 표시하지 않은 임시 탭은 종료 시 닫힐 수 있다. 빈 탭·오류 페이지·조사용 중간 탭은 표시하지 않는다. 인계·완료는 호스트 지침을 따른다. 이미 선택한 Chrome 연결은 유지하고 새 작업 시작 시 호스트가 요구하는 세션 이름을 지정한다.

## 일반 Windows 앱

CUA가 제공되면 해당 런타임 지침을 따른다. 첫 셀은 호스트가 지정한 단일 초기화 호출만 한다. Windows에서는 반환된 창 ID를 사용한다. 목록 확인이 허용된 경우에만 목록을 읽고 출력은 후보만 남긴다. 창 번호를 임의로 정하지 않는다.

1. cua.listApps({emit:false})에서 대상 앱을 찾는다. 열기 지시가 있고 창이 없을 때만 cua.computer.launch_app({app:appId})로 반환된 ID를 한 번 실행한 뒤 목록을 갱신한다. 목록에서 누락된 열린 창은 지원 시 cua.listWindows({emit:false})로 확인한다. 같은 앱의 문서가 여럿이면 제목까지 대조한다.
2. 단일 대상에 var deskApp = await cua.getApp({windowId})를 사용한다. 열기만 요청했다면 접근성 상태에서 정상 창을 확인하고 끝낸다. 메뉴·버튼은 최신 접근성 인덱스로 await deskApp.click(index), 텍스트는 편집 영역을 선택하고 포커스를 확인한 다음 await deskApp.typeText(text), 제어 키는 await deskApp.pressKey("Return")을 사용한다. 각 동작 직후 await deskApp.getAXState()로 변화를 읽는다. 텍스트 입력에 Enter를 덧붙이지 않는다.
3. 접근성 정보가 부족할 때만 해당 창 getScreenshot()을 쓴다. 방금 확인한 영역의 screenshotId와 영역 내 좌표로 click([x,y],{screenshotId}), scroll([x,y],"down",{pixels:400,screenshotId}), drag([x,y],[u,v],{screenshotId})를 사용한다. 다른 창이나 메뉴로 넘어가면 새로 관찰한다.
4. 여러 단계가 이어지는 일반 사무 작업에는 [도우미](../scripts/computer74.mjs)의 필요한 함수 정의만 CUA 셀에 직접 정의할 수 있다. CUA에서 파일·모듈을 불러오거나 export 구문을 실행하지 않는다. skyWindow는 후보를 좁히고 skyPage는 주소와 표시 문구를 대조한다. skyDesk를 정의할 때 skyBrief를 함께 정의한다. skyDesk는 한 번 쓴 관찰 번호를 폐기하고 결과를 짧게 돌려준다. 코드와 아래 예시는 호스트 정책을 대신하지 않는다. 진료 앱에는 이 도우미를 사용하지 않는다.

```js
var desk = skyDesk(deskApp,{office:true, mode:"act"})
var before = await desk.see("찾기")
nodeRepl.write(before)
```

관찰 결과를 검토한 후에만 다음 셀에서 실제로 확인한 인덱스와 줄을 넣는다. 지원하지 않는 인덱스 표기라면 추정하지 않는다.

```js
var after = await desk.act(before.token,{kind:"click",index:observedIndex,line:observedLine},"검색")
nodeRepl.write(after)
```

read는 읽기, step은 한 동작, act는 단계별 실행이다. see("",true)는 새 화면 관찰이다. type은 focus와 text, key는 key, point는 at과 region, drag는 to, scroll은 direction과 pixels를 추가한다. verify는 다음 결과를 검토하라는 뜻이다. 화면이 바뀌지 않은 동안만 desk.filter(after.token,"검색")로 같은 관찰을 다시 추린다. 반환된 새 token만 유효하다. 그림·조작·실패 후에는 이전 관찰을 재사용하지 않는다. 축약된 행은 입력에 사용할 수 없다. 오류로 전송 여부가 불명확하면 읽기만 한다. 중단 시 desk.stop()을 호출한다.

## 다른 호스트와 한계

- CUA 없이 Windows Computer Use 전용 스킬이 제공된 경우 그 SKILL.md, guidance.md, confirmations.md를 읽고 node_repl에서 @oai/sky를 초기화한다. list_apps → 유일한 반환 창 → get_window → get_window_state 순으로 선택한다. 일반 창에는 include_screenshot:false, include_text:true부터 쓴다. 관찰과 1회 입력을 다른 셀로 구분하고 입력 직후 상태를 갱신한다. CUA의 인자나 핸들을 여기서 재사용하지 않는다.
- 명시한 모니터가 있으면 해당 화면 경계를 증명할 수 있는 도구만 사용한다. 창 ID, 좌표 원점, 주 화면만으로 DISPLAY 번호를 유추하지 않는다. 위치를 검증할 수 없으면 창 기준으로 전환해도 되는지 한 번 묻는다. 사용자 동의 전에는 다른 모니터에 열지 않는다.
- 입력이 필요 없는 “위치만”, “방법만”, “계획만”은 실행하지 않는다. 모달·잠금·포커스 이동·권한 요청·사용자 개입 시 멈춘다. 일시적인 조회 실패는 호스트가 허용한 범위에서만 복구한다. 결과가 불명확한 입력은 반복하지 않는다. 인증·권한 변경·외부 전송·삭제·결제·진료는 해당 호스트의 확인 또는 인계 절차를 따른다.
