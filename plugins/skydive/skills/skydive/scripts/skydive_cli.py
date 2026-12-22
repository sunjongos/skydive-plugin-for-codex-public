"""Local Codex adapter. No listening service, global configuration or remote calls."""
import argparse
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import re
import sys
from types import ModuleType

from safe4 import local, read, digest, unique, save
from intent5 import interrupt, private_context, hold, external
from harness4 import norm, protect
from constitution52 import FORBIDDEN, TRANSFER, PAUSE

ENGINE = Path.home()/'.gemini/config/skills/computer-use/scripts/skydive_engine.py'
PIN = 'ab83241acd627bac484620b66d6abbc3dfee737db1d66542058c0161735df4e0'
MEDICAL = re.compile('emr|ocs|ehr|pacs|infinitt|clinical|patient|medicalrecord|mhis|hismain|환자|진료|차트|의무기록|처방|전자기록|경과기록|이엠알|오씨에스|오시에스')
SECRET = re.compile('otp|2fa|password|비밀번호|인증번호|인증서|주민번호|계좌번호|로그인|은행|뱅킹|금융|결제|카드번호|송금|공동인증|암호|보안코드')
ID = re.compile(r'[\w.+-]+@[\w.-]+|\d{6}[- ]?[1-8]\d{6}|01[016789][- ]?\d{3,4}[- ]?\d{4}|[0-9]{6,}|성명|환자명|등록번호|생년월일|연락처|병록번호|주민등록|주소\s*[:：]')
class Stop(Exception):
    pass

def require(ok, code='invalid_request'):
    if not ok:
        raise Stop(code)

def sensitive(text):
    s=norm(text)
    return bool(MEDICAL.search(s) or SECRET.search(s) or private_context(s)
                or protect(text)=='protected' or ID.search(text))

def route(text):
    s=norm(text)
    if interrupt(text) or re.search(PAUSE,s):
        return 'stop'
    if not text.isprintable() or not s or len(text)>96:
        return 'hold'
    if s in ('비식별경과기록초안','비식별경과기록지초안','비식별soap초안','비식별오더초안','비식별경과기록오더초안'):
        return 'draft_only'
    if sensitive(text) or re.search(FORBIDDEN,s):
        return 'protected'
    if re.search('대신|말고|말아|하지마|취소|아니|금지|아닌|말라|안돼|안해|누르지|눌러주지|누르면안|클릭금지|하지않|클릭말|never|dont|donot',s) or hold(s) or external(s) or re.search(TRANSFER+'|제출|서명|확정|submit|send|pay|delete|누르지|하지말|클릭하지',s):
        return 'hold'
    if '백업' in s and '파일' in s:
        return 'backup'
    # Offline hints only. The agent selects a host tool and verifies its own scope.
    if re.search('열지|띄우지|쓰지|입력하지|말아줘|하지는마|하지는말|안열|실행안|클릭없이',s):
        return 'hold'
    if re.search('네이버|naver|크롬|chrome|엣지브라우저|브라우저|웹사이트|새탭|https?://',text.casefold()):
        if re.search('위치|어디|어딨|안내|설명|방법|확인만|읽기만',s):
            return 'inspect'
        if re.search('열어|열자|켜줘|띄워|실행|검색|이동|접속|눌러|클릭|스크롤|입력|open',s):
            return 'browser_preview'
    if '스크롤' in s and ('아래' in s or '위로' in s):
        return 'scroll_preview'
    if re.search('버튼|메뉴|계산기|메모장|도구모음',s):
        if re.search('위치|어디|어딨|찾아|알려|안내|표시만|보여|읽어|확인만',s):
            return 'inspect'
        if re.search('누르|눌러|클릭|선택해',s):
            return 'invoke_preview'
    if re.search('메모장|계산기|그림판|탐색기|파워포인트|워드|앱에서|창에서|프로그램',s):
        if re.search('위치|어디|어딨|안내|설명|방법|확인만|읽기만',s):
            return 'inspect'
        if re.search('열어|열자|켜줘|띄워|실행|클릭|드래그|입력|붙여넣|선택해|눌러',s):
            return 'desktop_preview'
    import jev7
    r=jev7.plan(text)
    return r['route'] + (('/'+r['intent']) if r.get('intent') else '')

def routes(req):
    rows=req if type(req)==list else [req]
    require(1<=len(rows)<=64 and all(type(t)==str and len(t)<=4096 for t in rows))
    # A cancellation anywhere invalidates an entire pending request.
    if any(interrupt(t) or re.search(PAUSE,norm(t)) for t in rows):
        return dict(routes=['stop'],execution='none',grants_permission=False)
    return dict(routes=[route(t) for t in rows],execution='none',grants_permission=False)

def engine(path=ENGINE):
    require(path.is_file(),'engine_missing')
    source=read(path)
    require(digest(source)==PIN,'engine_version_mismatch')
    mod=ModuleType('skydive_engine')
    mod.__file__=str(path)
    exec(compile(source,str(path),'exec'),mod.__dict__)
    # Never let upstream create or reset a local policy on a read error.
    pol=json.loads(read(mod.POLICY_PATH).decode('utf-8-sig'),object_pairs_hook=unique)
    require(type(pol)==dict and type(pol.get('blocked_apps'))==list and pol['blocked_apps']
            and all(type(s)==str and s.strip() for s in pol['blocked_apps']),'policy_invalid')
    pol['blocked_apps']=sorted(set(pol['blocked_apps']+mod.DEFAULT_BLOCKED_APP_KEYWORDS))
    mod.load_policy=lambda:pol
    return mod

def call(mod,args):
    out=io.StringIO()
    with contextlib.redirect_stdout(out):
        rc=mod.main(args)
    require(rc==0,'engine_failed')
    return json.loads(out.getvalue())

def check():
    m=engine()
    p=call(m,['policy'])
    missing=[x for x in ('uiautomation','win32gui','win32process','psutil','pyautogui')
             if importlib.util.find_spec(x) is None]
    return dict(engine='be9edac',policy='ok',blocked_keywords=len(p['blocked_apps']),
                missing_ui=missing,windows=sys.platform=='win32',screen_tested=False)

def backup(req):
    require(type(req)==dict and set(req)=={'source','folder'})
    src,dest=local(req['source']),local(req['folder'])
    require(src.is_file() and src.suffix.lower() in ('.xlsx','.csv','.txt','.md','.pptx','.docx','.pdf','.html','.json')
            and not sensitive(src.name) and src.stat().st_size<=64*1024*1024,'check_local_file')
    require(dest.parent.is_dir() and not dest.exists(),'new_folder_required')
    m=engine()
    dest.mkdir()
    m.BACKUP_DIR=dest
    m.STATE_DIR=dest
    result=call(m,['backup','--path',str(src)])
    require(result.get('backed_up') is True,'backup_failed')
    copy=local(result['backup_path'])
    require(copy.parent==dest and digest(read(copy,67108864))==result['sha256']==digest(read(src,67108864)),
            'backup_mismatch')
    return dict(verified=True,backup_id=result['backup_id'],sha256=result['sha256'],bytes=result['size_bytes'])

def draft(req):
    fields={'S':'주관적 정보','O':'객관적 정보','A':'평가','P':'계획'}
    require(type(req)==dict and set(req)-{'orders'}=={'deidentified','sections','output'} and req['deidentified'] is True)
    parts=req['sections']
    orders=req.get('orders',[])
    require(type(parts)==dict and parts.keys()<=fields.keys())
    require(type(orders)==list and len(orders)<=40 and all(type(v)==str and v.isprintable() for v in orders))
    require(len('\n'.join(orders))<=8000)
    require(all(type(v)==str and v.strip() and len(v)<=4000 and not ID.search(v)
                and not SECRET.search(norm(v)) and all(x.isprintable() or x=='\n' for x in v)
                for v in [*parts.values(),*orders]),'check_for_identifiers')
    out=local(req['output'])
    require(not ID.search(out.name) and not MEDICAL.search(norm(out.parent.name)),'check_output')
    if out.suffix.lower()=='.html':
        from review71 import render
        result=save(out,render(parts,orders),'.html')
        return dict(result,orders=len(orders),chart_saved=False,issued=False)
    require(parts or orders)
    body=['경과기록 초안  |  의료진 검토 전  |  미서명']
    for k,label in fields.items():
        body.extend(['',f'[{k}] {label}',parts.get(k,'[미제공]')])
    if orders:
        body.extend(['','[오더 원문 · 미발행]',*orders])
    result=save(out,'\n'.join(body)+'\n','.txt')
    return dict(result,missing=[k for k in fields if k not in parts],chart_saved=False,issued=False,orders=len(orders))

def dispatch(cmd,req):
    if cmd=='check':
        return check()
    if cmd=='route':
        return routes(req)
    if cmd=='backup':
        return backup(req)
    if cmd=='draft':
        return draft(req)
    from scoped71 import desktop
    return desktop(cmd,req)

def main():
    parser=argparse.ArgumentParser(description='SKYDIVE Codex CLI 7.1')
    parser.add_argument('command',choices=('route','check','backup','draft','perceive','batch','act'))
    cmd=parser.parse_args().command
    try:
        req=None
        if cmd!='check':
            raw=sys.stdin.buffer.read(65537)
            require(len(raw)<=65536)
            req=json.loads(raw.decode('utf-8-sig'),object_pairs_hook=unique)
        result=dict(ok=True,**dispatch(cmd,req))
    except Exception as e:
        result=dict(ok=False,error=str(e) if isinstance(e,Stop) else 'check_input_or_environment',
                    retry=False)
    print(json.dumps(result,ensure_ascii=False,separators=(',',':')))
    return 0 if result['ok'] else 2

if __name__=='__main__':
    sys.modules['skydive_cli']=sys.modules[__name__]
    sys.exit(main())
