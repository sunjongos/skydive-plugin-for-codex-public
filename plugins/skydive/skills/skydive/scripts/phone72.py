"""Private LAN, time limited, one upload. Independent of all other phone apps."""
import argparse, base64, hashlib, ipaddress, json, os, re, secrets, socket, sys, threading, time, tempfile, uuid
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from safe4 import local

ROOT=Path.home()/'Documents'/'CodexSkydive'/'MobileInbox'
CAP=100*1024*1024
TYPES={'jpg','png','webp','mp4','mov','webm','3gp'}
PAGE="""<!doctype html><html lang="ko"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta charset="utf-8"><title>Codex Skydive · 휴대폰 입력</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f1f5f8;color:#102e43;font:16px/1.65 system-ui;word-break:keep-all}
main{padding:24px 20px;max-width:550px;margin:auto}b{font-size:12px;color:#087268;letter-spacing:.15em}
h1{letter-spacing:-.04em;font-size:27px;margin:6px 0}p{margin:0 0 18px;color:#426276}section{display:grid;grid-template-columns:1fr 1fr;gap:10px}
label,button{background:white;border:1px solid #c8d6df;border-radius:14px;text-align:center;padding:18px 4px;font-weight:bold;cursor:pointer}
label:last-child{grid-column:span 2}button{width:100%;font:inherit;font-weight:bold;color:white;background:#086d64;border:0}
button:disabled{opacity:.48}input{display:none}small{display:block;margin:16px 0;color:#715111}
#state{padding:15px 0;font-weight:bold}#reset{border:0;background:transparent;color:#435769;padding:12px}progress{width:100%}
</style><main><b>CODEX / SKYDIVE</b><h1>휴대폰에서 PC로 보내기</h1>
<p>사진과 동영상을 골라 한 번에 보내세요. 최대 10개, 합계 100 MiB까지입니다.</p>
<section><label>사진 촬영<input type="file" accept="image/*" capture="environment"></label><label>동영상 촬영<input type="file" accept="video/*" capture="environment"></label>
<label>앨범에서 여러 개 선택<input type="file" multiple accept="image/jpeg,image/png,image/webp,video/mp4,video/webm,video/quicktime,video/3gpp"></label></section>
<div id="state" role="status"></div><progress id="bar" value="0" max="100" hidden></progress>
<button id="send" disabled>PC 수신함으로 보내기</button><button id="reset">선택 취소</button>
<small>신뢰하는 같은 Wi-Fi 전용입니다. 전송은 HTTP 평문입니다. 환자 정보, 진료 화면, 신분증과 민감한 자료를 보내지 마세요. 파일에 위치 정보가 포함될 수 있습니다.</small></main>
<script>
const key=location.hash.slice(1), el=id=>document.getElementById(id);
history.replaceState(null,'',location.pathname);
let files=[], busy=false;
function draw(){
 const total=files.reduce((n,f)=>n+f.size,0);
 el('state').textContent=!key?'PC의 QR을 다시 스캔하세요.':files.length?files.length+'개 선택 · '+(total/1048576).toFixed(1)+' MiB':'촬영하거나 앨범에서 선택하세요.';
 el('send').disabled=busy||!key||!files.length||files.length>10||total>104857600;
 el('reset').disabled=busy;document.querySelectorAll('input').forEach(x=>x.disabled=busy);
}
document.querySelectorAll('input').forEach(x=>x.onchange=()=>{if(!busy)files.push(...x.files);x.value='';draw()});
el('reset').onclick=()=>{files=[];draw()};
el('send').onclick=()=>{
 if(busy||el('send').disabled)return;busy=true;draw();const xhr=new XMLHttpRequest();
 xhr.open('POST','/receive');xhr.setRequestHeader('X-Session',key);
 xhr.setRequestHeader('X-Parts',files.map(f=>f.size).join(','));xhr.timeout=140000;
 el('bar').hidden=false;xhr.upload.onprogress=e=>{if(e.total)el('bar').value=e.loaded*100/e.total};
 xhr.onload=()=>{if(xhr.status==201){files=[];el('state').textContent='수신 완료 · Codex에 “휴대폰 자료 '+xhr.responseText+' 확인해 줘”라고 하세요.'}
 else{busy=false;draw();el('state').textContent='형식·용량·연결 시간을 확인하세요. JPEG, PNG, WebP, MP4, MOV, 3GP, WebM을 지원합니다.'}};
 xhr.ontimeout=xhr.onerror=()=>{el('state').textContent='전송 결과를 PC 수신함에서 확인하세요. 자동 재전송하지 않습니다.'};
 xhr.send(new Blob(files,{type:'application/octet-stream'}));
};draw();
</script></html>"""

def need(test):
    if not test: raise ValueError('check input')

def media(header):
    if header.startswith(b'\xff\xd8\xff'):return 'jpg'
    if header.startswith(b'\x89PNG\r\n\x1a\n'):return 'png'
    if header.startswith(b'RIFF') and header[8:12]==b'WEBP':return 'webp'
    if header.startswith(b'\x1aE\xdf\xa3') and b'webm' in header:return 'webm'
    if header[4:8]==b'ftyp':
        b=header[8:12]
        if b in (b'isom',b'mp41',b'mp42',b'avc1',b'M4V ',b'iso2',b'iso5',b'iso6',b'hvc1'):return 'mp4'
        if b==b'qt  ':return 'mov'
        if b.startswith(b'3gp'):return '3gp'
    raise ValueError('unsupported')

def ingest(stream,sizes,root,active):
    need(1<=len(sizes)<=10 and sum(sizes)<=CAP and min(sizes)>=16)
    root=local(root)
    root.mkdir(parents=True,exist_ok=True)
    code=secrets.token_hex(5)
    dest=root/code
    with tempfile.TemporaryDirectory(prefix='.partial-',dir=root) as tmp:
        items=[]
        for i,left in enumerate(sizes):
            h=hashlib.sha256()
            header=stream.read(min(left,256))
            ext=media(header)
            name=f'{i+1:02}.{ext}'
            with (Path(tmp)/name).open('xb') as out:
                block=header
                while left:
                    need(block and active())
                    out.write(block)
                    h.update(block)
                    left-=len(block)
                    if left:block=stream.read(min(left,131072))
            items.append(dict(file=name,size=sizes[i],sha256=h.hexdigest()))
        (Path(tmp)/'receipt.json').write_text(json.dumps(items),'utf8')
        need(active() and not dest.exists())
        Path(tmp).rename(dest)
    return code

def lookup(code,root=ROOT):
    need(re.fullmatch('[0-9a-f]{10}',code))
    path=local(root/code)
    receipt=local(path/'receipt.json')
    need(receipt.stat().st_size<5000)
    items=json.loads(receipt.read_text('utf8'))
    need(type(items)==list and 1<=len(items)<=10)
    total=0
    for i,row in enumerate(items):
        name=row['file']
        need(re.fullmatch(r'[0-9]{2}\.[a-z0-9]+',name) and name[:2]==f'{i+1:02}' and name[3:] in TYPES)
        p=local(path/name)
        total+=p.stat().st_size
        need(total<=CAP and p.stat().st_size==row['size'])
        with p.open('rb') as f:
            need(media(f.read(256))==name[3:])
            f.seek(0)
            h=hashlib.sha256()
            for block in iter(lambda:f.read(131072),b''):h.update(block)
        need(h.hexdigest()==row['sha256'])
    return dict(folder=str(path),files=[r['file'] for r in items],verified=True)

def private(ip):
    return any(ipaddress.ip_address(ip) in ipaddress.ip_network(n) for n in ('192.168.0.0/16','10.0.0.0/8','172.16.0.0/12'))

def make_server(ip,root,ttl=300):
    need(private(ip) or ip=='127.0.0.1')
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_):pass
        def setup(self):
            super().setup()
            self.connection.settimeout(12)
        def send(self,status,body=b'',typ='text/plain'):
            self.send_response(status)
            self.send_header('Content-Type',typ+'; charset=utf-8')
            self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(body)
        def do_GET(self):
            if self.path!='/' or not self.server.active() or self.headers.get('Host')!=self.server.authority:
                return self.send(404)
            self.send(200,PAGE.encode(),'text/html')
        def reject(self,status):
            # On Windows closing a socket with unread input can reset the response.
            self.send(status)
            self.wfile.flush()
            try:
                self.connection.settimeout(.2)
                self.connection.shutdown(socket.SHUT_WR)
                self.rfile.read(65536)
            except OSError:pass
        def do_POST(self):
            s=self.server
            if (self.path!='/receive' or not s.active() or self.headers.get('Host')!=s.authority
                or self.headers.get('Origin')!='http://'+s.authority
                or not secrets.compare_digest(self.headers.get('X-Session','').encode(),s.key.encode())):
                return self.reject(403)
            try:
                raw=self.headers.get('X-Parts','')
                need(re.fullmatch(r'[0-9]{1,9}(?:,[0-9]{1,9}){0,9}',raw))
                sizes=list(map(int,raw.split(',')))
                need(not self.headers.get('Transfer-Encoding') and len(self.headers.get_all('Content-Length',[]))==1
                     and sum(sizes)==int(self.headers['Content-Length']))
                s.receipt=ingest(self.rfile,sizes,root,s.active)
            except (ValueError,TypeError,OSError):
                return self.reject(400)
            self.send(201,s.receipt.encode())
    class Receiver(HTTPServer):
        allow_reuse_address=False
        def handle_error(self,*args):pass
    srv=Receiver((ip,0),Handler)
    srv.authority='%s:%s'%srv.server_address
    srv.key=secrets.token_urlsafe(24)
    srv.deadline=time.monotonic()+ttl
    srv.receipt=None
    srv.stopped=threading.Event()
    srv.active=lambda:not srv.receipt and not srv.stopped.is_set() and time.monotonic()<srv.deadline
    srv.timeout=.4
    return srv

def serve(srv):
    with srv:
        while srv.active():srv.handle_request()

def qr(url):
    import cv2
    detector=cv2.QRCodeDetector()
    for version in (5,6,7,8,9):
        params=cv2.QRCodeEncoder_Params()
        params.version=version
        params.correction_level=cv2.QRCodeEncoder_CORRECT_LEVEL_M
        try:
            a=cv2.QRCodeEncoder_create(params).encode(url)
            a=cv2.copyMakeBorder(a,4,4,4,4,cv2.BORDER_CONSTANT,value=255)
            a=cv2.resize(a,None,fx=7,fy=7,interpolation=cv2.INTER_NEAREST)
            if detector.detectAndDecode(a)[0]==url:
                return cv2.imencode('.png',a)[1].tobytes()
        except cv2.error:
            continue
    raise ValueError('Cannot verify QR')

def window():
    import tkinter as tk
    from tkinter import ttk
    view=tk.Tk()
    view.title('Codex Skydive · 휴대폰 입력')
    view.configure(bg='#f2f5f7')
    view.resizable(False,False)
    def label(text,size=11,color='#13334a'):
        x=tk.Label(view,text=text,bg='#f2f5f7',fg=color,font=('Malgun Gothic',size),justify='left')
        x.pack(padx=24,pady=7)
        return x
    label('CODEX   /   SKYDIVE',11,'#057369')
    label('휴대폰 사진과 동영상 받기',17)
    label('신뢰하는 같은 Wi-Fi에서만 사용하세요.\n5분간 한 번만 수신합니다. HTTP 평문 전송입니다.\n진료 화면·환자 정보·민감한 자료는 보내지 마세요.')
    ips=sorted({x[4][0] for x in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET) if private(x[4][0])})
    if not ips:
        label('사설망 IPv4 주소를 찾지 못했습니다. Wi-Fi를 확인하세요.')
        view.mainloop();return
    combo=ttk.Combobox(view,values=ips,state='readonly',width=25)
    combo.current(0);combo.pack(pady=7)
    image=label('')
    msg=label('전화와 같은 네트워크에 연결된 PC 주소를 고르세요.')
    active=[]
    def close():
        for server in active:server.stopped.set()
        view.destroy()
    def start():
        try:
            srv=make_server(combo.get(),ROOT)
            active.append(srv)
            photo=tk.PhotoImage(data=base64.b64encode(qr('http://'+srv.authority+'/#'+srv.key)).decode())
            image.config(image=photo)
            image.image=photo
            combo.configure(state='disabled')
            btn.configure(text='수신 중단',command=close)
            threading.Thread(target=serve,args=(srv,),daemon=True).start()
            def tick():
                if srv.active():
                    msg.config(text='휴대폰 카메라로 QR을 스캔하세요. 남은 시간 '+str(max(0,int(srv.deadline-time.monotonic())))+'초')
                    view.after(350,tick)
                else:
                    image.config(image='')
                    msg.config(text=('수신 완료 · Codex에 아래처럼 요청하세요.\n휴대폰 자료 '+srv.receipt+' 확인해 줘') if srv.receipt else '시간이 만료됐습니다. 창을 닫고 다시 실행하세요.')
                    btn.configure(text='닫기',command=close)
            tick()
        except Exception:
            for srv in active:srv.stopped.set();srv.server_close()
            msg.config(text='시작 실패 · Python OpenCV 설치와 네트워크를 확인하세요.')
    btn=ttk.Button(view,text='비진료 전용 PC입니다 · QR 열기',command=start)
    btn.pack(padx=24,pady=18,ipadx=12,ipady=7)
    view.protocol('WM_DELETE_WINDOW',close)
    view.mainloop()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['open','get'])
    p.add_argument('code',nargs='?')
    args=p.parse_args()
    if args.action=='open':window()
    else:
        try:print(json.dumps(lookup(args.code or ''),ensure_ascii=False))
        except Exception:sys.exit('Receipt invalid, missing or changed.')
