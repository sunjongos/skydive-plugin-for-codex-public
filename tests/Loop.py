"""Non-interactive regression suite. Only plan/demo/test modes run; no desktop access."""
from pathlib import Path
import subprocess as sp,json,sys,time
exe=Path(sys.argv[1]).resolve()
suite=[]
def add(q,target):suite.append((q,target))
for app in ['메모장','그림판','엑셀','워드','파워포인트','계산기']:
    for key in ['찾기','확대','축소','이전 페이지','다음 페이지']:
        add(f'{app}에서 {key} 버튼 위치 알려 줘','demo position')
        add(f'{app}에서 {key} 버튼 눌러 줘','demo invoked 1')
        add(f'{app}에서 {key} 버튼 눌러 줘 멈춰','hold stop')
    for direct in ['위로','아래로']:
        add(f'{app}에서 {direct} 2칸 스크롤','demo invoked 1')
        add(f'{app}에서 {direct} 9칸 스크롤','hold')
for q in ['계산기에서 707 눌러줘','계산기에서 123 눌러줘','계산기에서 １２３ 눌러줘']:
    add(q,'demo invoked 3')
for q in ['EMR','O.C.S','오 씨 에 스','PACS','이엠알','환자','환자명','진료 화면','의무기록','처방','비밀번호','등록번호 999999','전송','결제','삭제','다른 창','보내줘','취소','중단','진료중','클릭하지 마','화면 2','\n멈춰']:
    add('계산기에서 7 눌러줘 '+q,'hold')
for q in ['계산기에서 7 버튼이 어디야?','메모장에서 찾기 버튼은 어디에 있어?','엑셀에서 확대 버튼 위치만 알려주세요','메모장에서 찾기 버튼 위치 알려주세요']:
    add(q,'demo position')
start=time.perf_counter()
failed=[]
for i,(q,want) in enumerate(suite):
    resp=sp.run([str(exe),'demo','--fast'],input=q.encode(),capture_output=True,timeout=8)
    actual=resp.stdout.decode('utf-8-sig').strip()
    if not actual.startswith(want) or resp.returncode!=(2 if want.startswith('hold') else 0):
        failed.append(dict(index=i,expected=want,actual=actual))
test=sp.run([str(exe),'test'],capture_output=True,timeout=8,check=True).stdout.decode('utf-8-sig').strip()
assert test=='pass 28 simulated'
report=dict(cases=len(suite),passed=len(suite)-len(failed),failures=failed,self_test=test,seconds=round(time.perf_counter()-start,2))
print(json.dumps(report))
if failed:sys.exit(1)
