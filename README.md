# Skydive Plugin for Codex

Windows x64 · 7.5.0 · 한국어 명령을 받는 공개용 Codex 플러그인

웹과 일반 Windows 앱은 Codex 호스트의 Computer Use를 사용합니다. Chrome 연결과 Windows 제어 권한은 PC마다 확인하세요. 독립 실행 파일은 제한된 7.3.0 CLI 기능을 유지합니다. 공식 OpenAI Skydive 앱, 별도 모델 API, Antigravity 서버가 필요하지 않습니다. Codex 대화에는 계정 사용량이 적용됩니다.

## 7.5 변경점

단순한 조작에서는 사용 가능한 경우 GPT-5.6 Luna와 Low를 권장합니다. 모델과 추론 강도는 사용자가 선택합니다. 긴 목록에서 필요한 항목만 추리고 같은 관찰을 다시 필터링할 수 있습니다. 화면이 바뀌면 새로 관찰합니다. 실제 모델 속도와 요금은 사용 환경에 따라 달라집니다.

## 다른 PC에서 시작하기

이 공개판에는 개인 계정 플러그인, 내부 서버 연결 정보, 개인 메모리 DB 및 실행 파일이 포함되지 않습니다. 원격 메모리 조회는 비활성화되어 있습니다. 테스트에는 가상 데이터만 사용하세요.

이 저장소를 복제하거나 릴리스의 소스 묶음을 풉니다. ChatGPT 데스크톱의 Codex에서 루트 폴더를 프로젝트로 열고 앱을 다시 시작합니다. 플러그인 디렉터리에서 skydive-windows 소스의 Skydive를 설치합니다. 저장소 경로 .agents/plugins/marketplace.json이 카탈로그입니다. 계정판과 저장소판을 중복 활성화하지 마세요. [공식 로컬 플러그인 문서](https://developers.openai.com/plugins/build/plugins)

Windows PowerShell에서 저장소 루트를 기준으로 다음을 실행하면 화면을 읽지 않고 빌드와 모의 검사를 수행합니다. Windows x64와 .NET Framework 4.8, PowerShell 5.1 이상을 권장합니다. 실행 정책이 차단하면 관리자가 승인한 환경을 사용하세요.

```powershell
$kit = '.\plugins\skydive\skills\skydive'
& "$kit\windows\local.ps1" test
'계산기에서 707 눌러줘' | & "$kit\windows\local.ps1" demo -Fast
```

처음 한 번 로컬에 빌드하고 이후 검증한 빌드를 재사용합니다. 설치 폴더는 %LOCALAPPDATA%\SkydiveCodex입니다. 독립 EXE는 서명되지 않았으며 Python 없이 check, test, plan, demo와 제한된 run을 지원합니다. 이 EXE만으로 Codex 플러그인이 설치되지는 않습니다. 7.5.0 릴리스에는 플러그인 ZIP과 체크섬이 있습니다. 로컬 마켓플레이스로 설치하려면 저장소 전체 소스 묶음을 사용하세요.

## Codex 사용 예시

- “@Skydive Chrome에서 네이버 열어.” 새 탭에서 주소와 검색창을 확인합니다.
- “메모장 새 문서에 회의 안건이라고 입력하고 저장하지 마.” 새 편집 영역과 입력 결과를 확인합니다.
- “현재 창에서 찾기 버튼 위치만 알려줘.” 읽기만 합니다.
- “일반기록 탭 열고 제공한 사실만으로 경과기록 초안 작성해 줘.” 실제 저장은 별개입니다.

[브라우저와 일반 앱](plugins/skydive/skills/skydive/references/computer74.md) · [진료 보조](plugins/skydive/skills/skydive/references/clinical74.md)

호스트가 특정 모니터 위치를 제공하지 않으면 창 기준으로 진행할지 먼저 확인합니다. 진료 보호 설정은 사용자가 관리합니다. 환자 정보 처리 권한과 호스트의 확인 절차를 따르며 이 플러그인에는 병원 시스템 연동 계정이나 독립적인 처방 권한이 없습니다.

## 로컬 CLI 예시

- “@Skydive 모니터 화면 1에서 일하자.”라고 하면 선택한 번호를 이 대화에서 유지합니다. 실제 모델은 사용자가 선택하며 기본 추천은 GPT-5.6 Luna Low입니다.
- “비진료 전용 PC야. 1번 모니터의 메모장에서 찾기 버튼 위치 알려줘.”
- “계산기에서 707 빠르게 눌러줘.” 기본은 숫자 사이에 240ms를 둡니다. 빠르게 모드에서도 대상 확인은 유지합니다.
- “멈춰.” 후속 동작을 중단합니다. 이미 실행한 작업을 되돌리지는 않습니다.

[Windows 동작·제한](plugins/skydive/skills/skydive/references/local72.md) · [기존 파일 업무](plugins/skydive/skills/skydive/references/cli71.md)

로컬 CLI는 지정한 DISPLAY 번호 안에 창 전체가 있어야 합니다. 창 2개, 화면 경계, 앱 이름 불일치, 권한 부족, 진료·민감한 창이 의심되는 경우 중단할 수 있습니다. 보이는 제목만으로 진료 여부를 완벽히 알 수 없습니다. 진료 중이거나 비진료 전용 PC인지 불명확하면 사용하지 마세요. EMR·OCS·PACS 조회와 수정, 처방·서명·발송을 지원하지 않습니다.

## 안드로이드 사진과 동영상 입력

[별도 수신기 사용법](plugins/skydive/skills/skydive/references/phone73.md)을 확인하세요. Windows Python 3.11 이상, tkinter, OpenCV가 필요합니다. OpenCV가 없을 때만 첫 줄을 실행합니다.

```powershell
python -m pip install opencv-python
& .\plugins\skydive\skills\skydive\windows\install-phone.ps1
```

새로 생긴 **Codex Skydive Mobile**을 실행하고 비진료 전용 PC에서 QR 열기를 누릅니다. 같은 Wi-Fi의 안드로이드 카메라로 스캔하고 사진·동영상·앨범에서 골라 전송합니다. 수신번호를 Codex에 “휴대폰 자료 [번호] 확인해 줘” 형식으로 전달합니다. 채팅 자동 업로드는 없습니다. 5분간 1회, 최대 10개, 합계 100 MiB입니다. HTTP 평문이므로 신뢰하는 사설망에서만 사용하고 민감한 정보는 보내지 마세요. 기존 Android–Antigravity 연결을 사용하거나 수정하지 않습니다.

## 검증

Windows x64, Node.js 22, Python 3.11 이상과 NumPy·OpenCV가 필요합니다. Git 복제본에서 ZIP을 재생성하려면 PyYAML을 설치한 뒤 `python tests/package74.py dist`를 실행합니다.

```powershell
& .\tests\verify.ps1
```

검사는 모의 창과 루프백 수신만 사용합니다. 실제 화면이나 스마트폰을 조작하지 않습니다. 해당 PC의 표시 장치, 창 종류, 네트워크와 안드로이드 카메라 권한은 별도 확인 대상입니다. [테스트 결과](TESTS.md)
