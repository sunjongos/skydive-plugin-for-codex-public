import assert from "node:assert/strict"
import {skyBrief, skyDesk} from "../plugins/skydive/skills/skydive/scripts/computer74.mjs"
let count=0
function check(a,b){assert.deepEqual(a,b); count++}
const sample = Array.from({length:30},(_,i)=>
  "  "+(100+i)+" hyperlink 상품 "+(i+1)+" 안경 "+(500000+i)+"원 무료배송 https://smartstore.naver.com/main/products/"+(1000+i)+"?ref="+"sample".repeat(55)).join("\n")
const page=skyBrief(sample,"상품")
check(page.hits,30)
check(page.excerpt.includes("?ref"),false)
check(page.excerpt.includes("products/1000"),true)
check(page.excerpt.length<=640,true)
check(page.next,6)
let rows=[], offset=0
do {
  const result=skyBrief(sample,"상품",offset)
  rows.push(...result.excerpt.split("\n"))
  offset=result.next
} while(offset!==null)
check(rows.length,30)
check(new Set(rows).size,30)
check(rows.every((s,i)=>s.includes((500000+i)+"원 무료배송")),true)
check(skyBrief("x".repeat(641)+"\nOK").skipped,1)
check(skyBrief("x".repeat(641)+"\nOK").excerpt,"OK")
check(skyBrief("no","other").hits,0)
check(skyBrief("a@example.org 010-0000-0000").excerpt,"[email] [phone]")
check(skyBrief("https://example.org/a?x=2").excerpt,"https://example.org")
check(skyBrief("a\nb","",1).excerpt,"b")
check(skyBrief("a".repeat(640)+"\nb").next,1)
assert.throws(()=>skyBrief(sample,"",-1),/filter/);count++
let reads=0, actions=0
let tree="17 button 열기\n18 button 저장\n19 button 닫기"
const app={async getAXState(){reads++;return tree},async click(){actions++}}
const desk=skyDesk(app,{office:true,mode:"act"})
const first=await desk.see("열기")
const second=desk.filter(first.token,"저장")
check(reads,1)
check(second.excerpt,"18 button 저장")
await assert.rejects(desk.act(first.token,{kind:"click",index:17,line:first.excerpt}),/observe/);count++
check(actions,0)
const after=await desk.act(second.token,{kind:"click",index:18,line:second.excerpt})
check(actions,1)
check(reads,2)
assert.throws(()=>desk.filter(second.token,""),/observe/);count++
tree="17 button 열기\n17 button 닫기"
const ambiguous=await desk.see("열기")
await assert.rejects(desk.act(ambiguous.token,{kind:"click",index:17,line:ambiguous.excerpt}),/element/);count++
tree="19 button https://example.org/a"
const redacted=await desk.see()
await assert.rejects(desk.act(redacted.token,{kind:"click",index:19,line:redacted.excerpt}),/element/);count++
check(actions,1)
const last=await desk.see()
desk.stop()
assert.throws(()=>desk.filter(last.token,""),/observe/);count++
if(process.argv.includes("--fixture")) console.log(JSON.stringify({sample}))
else console.log("Compact observation:",count,"checks passed")
