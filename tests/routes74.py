from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"plugins/skydive/skills/skydive/scripts"))
from skydive_cli import routes
cases={
    'browser_preview':['CHROME열어','네이버 열어','크롬에서 네이버 검색해','엣지 브라우저 열어','https://www.naver.com/ 열어'],
    'desktop_preview':['메모장에 안녕 입력해','그림판에서 드래그','계산기 열어','탐색기 열어','앱에서 파일 클릭'],
    'inspect':['네이버 검색창 위치만 알려줘','메모장 찾기 버튼 위치 알려줘'],
    'hold':['네이버 열지마','Chrome 열지 말아줘','메모장 열지 마'],
    'protected':['진료 기록','EMR 열어','환자 클릭'],
}
for label,rows in cases.items():
    for row in rows:
        actual=routes(row)
        assert actual==dict(routes=[label],execution="none",grants_permission=False),(row,actual)
assert routes(["크롬 열어","멈춰"])['routes']==['stop']
print("Offline Korean dispatch:",sum(map(len,cases.values()))+1,"checks passed")
