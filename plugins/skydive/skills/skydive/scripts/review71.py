"""Self-contained review sheet. Inputs are escaped text, never executable markup."""
from html import escape

def render(parts,orders):
    fields=''
    for key,title in [('S','주관적 정보'),('O','객관적 정보'),('A','평가'),('P','계획')]:
        fields+=f'<label><b>{key}</b> {title}<textarea id="{key}" maxlength="4000" rows="2" spellcheck="false" placeholder="미제공">{escape(parts.get(key,""))}</textarea></label>'
    return TEMPLATE.replace('<!--orders-->',escape('\n'.join(orders))).replace('<!--fields-->',fields)

TEMPLATE=r"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; form-action 'none'; base-uri 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SKYDIVE · 경과기록과 오더 검토</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f2f5f7;color:#172d40;font:15px/1.6 'Malgun Gothic',sans-serif;word-break:keep-all}
header{background:#132d40;color:white}header div,main{max-width:1180px;margin:auto;padding:20px 4%}
header div,footer,h2{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header strong{font-size:17px;letter-spacing:.13em}header span{color:#abe4da;font-size:13px}
h1{font-size:clamp(24px,3.5vw,34px);letter-spacing:-.05em;margin:5px 0}p{margin:0 0 18px;color:#4f6474}
.grid{display:grid;grid-template-columns:1.12fr 1fr;gap:20px;align-items:start}section{background:white;border:1px solid #d9e2e7;border-radius:14px;padding:22px}
h2{font-size:18px;margin:0 0 16px;border-bottom:1px solid #d9e2e7;padding-bottom:14px}small{color:#096b63;font-size:13px}
b{display:inline-block;width:24px;color:#08716b}label{font-weight:600;display:block;font-size:14px}
textarea{display:block;width:100%;resize:vertical;color:#152f41;border:1px solid #c2d1da;border-radius:7px;background:#fafcfd;padding:10px 12px;margin:6px 0 14px;font:15px/1.5 'Malgun Gothic',sans-serif}
textarea:focus{outline:2px solid #0d847d;outline-offset:1px}textarea::placeholder{color:#71818d}
pre{font:14px/1.6 'Malgun Gothic',sans-serif;white-space:pre-wrap;overflow-wrap:anywhere;margin:0}aside{border-left:3px solid #d19532;padding:8px 12px;background:#fff8ea;font-size:13px;margin:16px 0}
footer{margin-top:18px}button{background:#0a6964;color:white;border:0;padding:12px 18px;font:inherit;font-weight:bold;border-radius:8px;cursor:pointer}
button:disabled{background:#d9e2e7;color:#526574;cursor:default}input{accent-color:#0a6964}#status{font-size:13px;color:#875600;margin:10px 0}
@media(max-width:790px){.grid{grid-template-columns:1fr}section{padding:16px}header div{padding:14px 4%}}
</style></head>
<body><header><div><strong>SKYDIVE</strong><span>로컬 검토용　/　미서명　/　차트 미연결</span></div></header>
<main><h1>경과기록과 오더 검토</h1><p>비식별 문구만 입력하세요. 이름·환자번호·연락처를 제외하고, 의료진이 직접 지정한 내용만 옮기세요.</p>
<div class="grid"><section><h2>경과기록 <small id="count"></small></h2><!--fields-->
<label>오더 원문 · 한 줄에 한 항목<textarea id="orders" rows="3" maxlength="8000" spellcheck="false" placeholder="의료진이 지정한 문구만 입력"><!--orders--></textarea></label>
</section><section><h2>저장할 초안 <small id="lines"></small></h2>
<pre id="preview"></pre><aside>이 화면은 처방을 발행하거나 차트에 저장하지 않습니다. 자동으로 내용을 보관하지 않으므로 닫기 전에 초안을 저장하세요.</aside>
<label><input type="checkbox" id="consent"> 식별정보를 제외하고 원문과 대조했습니다.</label>
<footer><button id="save" disabled>검토용 TXT 저장</button></footer><div role="status" id="status"></div>
</section></div></main>
<script>
const el=id=>document.getElementById(id), keys=['S','O','A','P'],titles=['주관적 정보','객관적 정보','평가','계획'];
const sensitive=/[\w.+-]+@[\w.-]+|\d{6}[- ]?[1-8]\d{6}|01[016789][- ]?\d{3,4}[- ]?\d{4}|\d{6,}|성명|환자명|등록번호|생년월일|연락처|병록번호|주민등록|비밀번호|주소\s*[:：]/;
function refresh(change){
 if(change) el('consent').checked=false;
 const data=keys.map(k=>el(k).value),raw=el('orders').value,orders=raw.split('\n').filter(v=>v.trim());
 const n=data.filter(v=>v.trim()).length;
 const warn=[...data,raw].some(t=>sensitive.test(t.normalize('NFKC')));
 el('count').textContent=n+' / 4 항목 입력';
 el('lines').textContent='오더 '+orders.length+'건';
 const doc=['경과기록 초안  |  의료진 검토 전  |  미서명',...data.map((v,i)=>'['+keys[i]+'] '+titles[i]+'\n'+(v.trim()?v:'[미제공]')),'[오더 원문 · 미발행]\n'+(orders.length?orders.join('\n'):'[미제공]')].join('\n\n');
 el('preview').textContent=warn?'입력 내용을 다시 확인하세요.':doc;
 el('save').disabled=warn||!(n+orders.length)||!el('consent').checked;
 el('status').textContent=warn?'식별정보로 보이는 문구를 제거하세요.':!(n+orders.length)?'내용을 입력하면 미리보기에 반영됩니다.':!el('consent').checked?'입력한 내용을 검토한 후 확인란을 선택하세요.':'파일에 초안 표시가 포함됩니다.';
}
for(const k of [...keys,'orders'])el(k).oninput=()=>refresh(true);
el('consent').onchange=()=>refresh(false);
el('save').onclick=()=>{
 refresh(false);if(el('save').disabled)return;
 const link=document.createElement('a'),url=URL.createObjectURL(new Blob(['\uFEFF'+el('preview').textContent+'\n'],{type:'text/plain;charset=utf-8'}));
 link.href=url;link.download='SKYDIVE-검토용-초안.txt';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 el('status').textContent='TXT 다운로드를 요청했습니다. 브라우저 다운로드 목록에서 확인하세요.';
};
refresh(true);
</script></body></html>"""
