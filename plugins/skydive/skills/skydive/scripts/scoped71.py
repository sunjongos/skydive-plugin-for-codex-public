"""Guarded Windows controls for the CLI. Imported only for explicit desktop operations."""
from collections import deque
import math
from pathlib import Path
import tempfile
import time
import json
import re

from skydive_cli import Stop, call, engine, require, sensitive, digest, norm, route, MEDICAL

APPS={'notepad.exe','calculatorapp.exe','calculator.exe','mspaint.exe','wordpad.exe',
      'winword.exe','excel.exe','powerpnt.exe'}
BUTTONS={'찾기','확대','축소','이전 페이지','다음 페이지','크게 보기','작게 보기',
         'find','zoom in','zoom out','previous page','next page'}
CALC=set('0123456789') | set('영 일 이 삼 사 오 육 칠 팔 구 더하기 빼기 곱하기 나누기 같음'.split()) | set('zero one two three four five six seven eight nine plus minus equals'.split())
KINDS={'ButtonControl','TabItemControl','MenuItemControl','CheckBoxControl','RadioButtonControl'}

def allowed(app,label):
    return label.casefold() in BUTTONS or (app in {'calculatorapp.exe','calculator.exe'} and label.casefold() in CALC)

def suggestion(rows,request):
    """Only public navigation words and opaque candidate IDs may reach a reviewer."""
    labels=[(i,meta[0]) for i,(meta,_) in enumerate(rows[:45],1)
            if meta[0].casefold() in BUTTONS and meta[1]=='ButtonControl']
    hits=[i for i,name in labels if norm(name) in norm(request)]
    if len(hits)==1:
        return dict(path='local',index=hits[0])
    if hits or len(labels)<2 or len(labels)!=len(set(x[1] for x in labels)):
        return dict(path='clarify')
    return dict(path='review',model='gpt-5.6-luna',reasoning_effort='low',
                candidates=labels,model_called=False,grants_permission=False)

def shortlist(rows,request):
    query=norm(request)
    def score(row):
        label=norm(row[0][0])
        return len(label) if label and label in query else 0
    matches=sorted((r for r in rows if score(r)),key=score,reverse=True)
    return (matches or rows)[:5]

def validate(cmd,q):
    keys={'scope','window','request'}
    require(cmd in ('perceive','batch','act') and type(q)==dict and
            set(q)==(keys if cmd!='batch' else keys|{'snapshot','buttons'}))
    require(q['scope']=='nonclinical-only','nonclinical_required')
    for field in ('window','request'):
        s=q[field]
        require(type(s)==str and 0<len(s.strip())<=96 and s.isprintable() and not sensitive(s),'protected')
    intent=route(q['request'])
    if cmd=='act':
        require(intent in ('invoke_preview','scroll_preview'),'not_authorized')
        return action(q)
    require(intent=='invoke_preview' or (cmd=='perceive' and intent=='inspect'),'not_authorized')
    if cmd=='batch':
        require(type(q['snapshot'])==str and re.fullmatch('[a-f0-9]{64}',q['snapshot']))
        names=q['buttons']
        require(type(names)==list and 1<=len(names)<=8)
        require(all(type(s)==str and s.isprintable() and s.strip() and not sensitive(s)
                    and norm(s) in norm(q['request']) for s in names),'button_not_requested')
        require(len(names)==1 or (all(s.isdecimal() and len(s)==1 for s in names)
                and ''.join(re.findall('[0-9]',q['request']))==''.join(names)),'ambiguous_batch')

def action(q):
    """Only full affirmative commands can use the one-call fast path."""
    s=norm(q['request'])
    target=norm(q['window'])
    if s.startswith(target):
        s=re.sub('^(에서|창에서|창을|창|의)','',s[len(target):],count=1)
    wheel=re.fullmatch(r'(위로|아래로)(?:([1-5])칸)?스크롤(?:해|해줘|해주세요)?',s)
    if wheel:
        return {'scroll':int(wheel[2] or 3)*(1 if wheel[1]=='위로' else -1)}
    key=re.fullmatch(r'(.+?)(?:버튼)?(?:을|를)?(?:눌러|눌러줘|눌러주세요|클릭|클릭해|클릭해줘|클릭해주세요)',s)
    require(key and (key[1] in {norm(n) for n in BUTTONS|CALC} or re.fullmatch('[0-9]{1,8}',key[1])),
            'exact_command_required')
    name=key[1]
    return {'names':list(name) if name.isdecimal() else [name]}

class Window:
    def __init__(self,m,title):
        import win32gui, win32process, psutil
        import uiautomation
        self.m,self.title=m,title
        self.gui,self.process,self.ps,self.auto=win32gui,win32process,psutil,uiautomation
        self.identity=self.locate()
        self.app=self.identity[2]

    def locate(self):
        # Read only metadata needed for the veto. Never log or return other window names.
        matches=[]
        def visit(h,_):
            if not self.gui.IsWindowVisible(h):
                return
            name=self.gui.GetWindowText(h)
            if MEDICAL.search(norm(name)):
                raise Stop('clinical_context')
            if name==self.title or (self.title in ('메모장','Notepad','Excel','Word','PowerPoint','그림판')
                                    and name.endswith(' - '+self.title)):
                matches.append(h)
        self.gui.EnumWindows(visit,None)
        require(len(matches)==1,'no_unique_window')
        h=matches[0]
        pid=self.process.GetWindowThreadProcessId(h)[1]
        process=self.ps.Process(pid)
        app=process.name().casefold()
        actual=self.gui.GetWindowText(h)
        require(app in APPS and not sensitive(actual) and self.m.check_app_allowed(actual,app)[0],'app_denied')
        require(not self.gui.IsIconic(h) and (actual==self.title or actual.endswith(' - '+self.title)),'window_changed')
        return h,pid,app,process.create_time(),self.gui.GetWindowRect(h),digest(actual.encode())

    def guard(self):
        require(self.locate()==self.identity,'window_changed')

    def under_pointer(self,pos):
        h=self.identity[0]
        child=self.gui.WindowFromPoint(pos)
        return self.gui.GetForegroundWindow()==h and (child==h or self.gui.IsChild(h,child))

    def controls(self):
        self.guard()
        root=self.auto.ControlFromHandle(self.identity[0])
        require(root is not None and root.ProcessId==self.identity[1],'window_changed')
        result=[]
        nodes=deque([(root,0)])
        until=time.monotonic()+1.5
        count=0
        while nodes:
            ctrl,depth=nodes.popleft()
            count+=1
            require(count<=450 and time.monotonic()<until,'tree_limit')
            if ctrl.ProcessId!=self.identity[1] or ctrl.IsPassword or ctrl.IsOffscreen:
                continue
            kind=ctrl.ControlTypeName
            if kind in KINDS and ctrl.IsEnabled:
                label=self.m.redact_sensitive_ui_text(ctrl.Name or '')
                if (label and len(label)<=48 and label.isprintable() and not sensitive(label)
                        and not label.startswith('[REDACTED') and not self.m.is_high_risk_step({'label':label},{})[0]):
                    rect=ctrl.BoundingRectangle
                    if rect.width()>0 and rect.height()>0:
                        result.append(((label,kind,int(rect.left),int(rect.top),int(rect.width()),int(rect.height())),ctrl))
            if depth<10 and kind not in ('DocumentControl','EditControl'):
                nodes.extend((child,depth+1) for child in ctrl.GetChildren())
        self.guard()
        return result

def snapshot(win,rows):
    data=[win.identity,win.title,[meta for meta,_ in rows]]
    return digest(json.dumps(data,ensure_ascii=False).encode())

def find(win,rows,label):
    require(allowed(win.app,label),'unsupported_button')
    matches=[c for meta,c in rows if meta[0]==label and meta[1]=='ButtonControl']
    require(len(matches)==1,'button_not_unique')
    return matches[0]

def scroll(m,win,initial,amount,token):
    import pyautogui
    original=pyautogui.scroll
    attempted=False
    def guarded(delta):
        nonlocal attempted
        win.guard()
        pos=m.get_physical_cursor_pos()
        require(pos==initial and win.under_pointer(pos) and not m.is_escape_pressed(),'pointer_or_focus_changed')
        require(delta==amount and not attempted,'invalid_scroll')
        attempted=True
        original(delta)
    try:
        pyautogui.scroll=guarded
        try:
            result=call(m,['batch','--mode','skydive','--no-hud','--steps-json',
                           json.dumps([dict(op='scroll',clicks=amount)])])
        finally:
            pyautogui.scroll=original
        require(attempted and result.get('status')=='completed','interrupted')
        return dict(invoked=1,controls_changed=snapshot(win,win.controls())!=token,
                    outcome_verified=False,retry=False)
    except Exception as e:
        return dict(ok=False,error=str(e) if isinstance(e,Stop) else 'interrupted',uncertain=attempted,retry=False)

def run(m,win,cmd,q):
    initial=m.get_physical_cursor_pos()
    rows=win.controls()
    token=snapshot(win,rows)
    if cmd=='perceive':
        few=shortlist(rows,q['request'])
        answer=dict(buttons=[list(meta) for meta,_ in few],more=len(rows)>len(few),
                    execution='none',guidance=suggestion(few,q['request']))
        if route(q['request'])=='invoke_preview':
            answer['snapshot']=token
        return answer
    if cmd=='act':
        plan=action(q)
        if 'scroll' in plan:
            return scroll(m,win,initial,plan['scroll'],token)
        names=[]
        for key in plan['names']:
            options=[meta[0] for meta,_ in rows if meta[1]=='ButtonControl' and norm(meta[0])==key]
            require(len(options)==1,'button_not_unique')
            names.append(options[0])
    else:
        require(q['snapshot']==token,'stale_snapshot')
        names=q['buttons']
    for name in names:
        find(win,rows,name)
    done=[]
    pending=False
    # The stock CLI does substring matching. Replace that one backend with an exact,
    # freshly resolved InvokePattern. No coordinate, keyboard or foreground fallback.
    def invoke(window_query,control_name,action,value):
        nonlocal pending
        require(window_query==win.title and action=='invoke' and control_name==names[len(done)])
        fresh=win.controls()
        require(snapshot(win,fresh)==token,'stale_snapshot')
        c=find(win,fresh,control_name)
        pattern=c.GetInvokePattern()
        require(pattern is not None and c.IsEnabled and not c.IsPassword and not c.IsOffscreen
                and c.Name==control_name and c.ProcessId==win.identity[1],'control_changed')
        win.guard()
        require(math.dist(initial,m.get_physical_cursor_pos())<=48 and not m.is_escape_pressed(),'user_override')
        pending=True
        pattern.Invoke()
        done.append(control_name)
        pending=False
        win.guard()
        return {'ok':True}
    m.invoke_uia_background_action=invoke
    steps=[dict(op='background_invoke',window=win.title,control=name,label=name) for name in names]
    try:
        res=call(m,['batch','--mode','background','--no-hud','--steps-json',json.dumps(steps)])
        require(res.get('status')=='completed' and done==names,'incomplete')
        current=win.controls()
        return dict(invoked=len(done),controls_changed=snapshot(win,current)!=token,
                    outcome_verified=False,retry=False)
    except Exception as e:
        return dict(ok=False,error=str(e) if isinstance(e,Stop) else 'interrupted',
                    invoked=len(done),uncertain=pending,retry=False)

def desktop(cmd,q):
    validate(cmd,q)
    m=engine()
    require(m.sys.platform=='win32','windows_required')
    with tempfile.TemporaryDirectory() as tmp:
        # Never read a previous raw frame, badge file or untrusted workspace backup manifest.
        m.STATE_DIR=m.BACKUP_DIR=Path(tmp)
        m.LATEST_CACHE_JSON=Path(tmp)/'unused.json'
        return run(m,Window(m,q['window']),cmd,q)
