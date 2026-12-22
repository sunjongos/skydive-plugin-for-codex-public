import subprocess,json,sys,pathlib,tiktoken
enc=tiktoken.get_encoding('o200k_base')
def run(*args):return subprocess.check_output(args).decode('utf8')
fixture=run('node','tests/fast75.mjs','--fixture')
old=run('git','show','v7.4.0:plugins/skydive/skills/skydive/scripts/computer74.mjs')
new=pathlib.Path('plugins/skydive/skills/skydive/scripts/computer74.mjs').read_text(encoding='utf8')
code="""
let n=0
const app={async getAXState(){n++;return sample}}
const d=skyDesk(app,{office:true})
const result=[]
let r
for(const q of ["상품 1 안경","상품 2 안경","상품 3 안경","상품 4 안경","상품 5 안경","상품 6 안경"]){
  r=r&&d.filter?d.filter(r.token,q):await d.see(q)
  if(r.hits!==1||!r.excerpt.includes(q)||!r.excerpt.includes("무료배송"))throw Error("missing")
  result.push(r)
}
console.log(JSON.stringify({n,result}))
"""
for label,source in [('7.4',old),('7.5',new)]:
    row=json.loads(subprocess.check_output(['node','--input-type=module'],input=('const {sample}='+fixture+';\n'+source+'\n'+code).encode()))
    print(label,row['n'],sum(len(enc.encode(json.dumps(r,ensure_ascii=False,separators=(',',':')))) for r in row['result']))
