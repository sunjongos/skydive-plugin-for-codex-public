import assert from "node:assert/strict"
import {readFileSync} from "node:fs"
import {skyWindow,skyPage,skyDesk} from "../plugins/skydive/skills/skydive/scripts/computer74.mjs"
import {clinicalStep} from "../plugins/skydive/skills/skydive/scripts/clinical74.mjs"
let total=0
function check(a,b){assert.deepEqual(a,b); total++}
async function reject(p,re){await assert.rejects(p,re); total++}
const apps=[{id:"test",windows:[{title:"A",id:1},{title:"B",id:2}]}]
check(skyWindow([], "test").status,"check-app")
check(skyWindow(apps,"test").status,"check-window")
check(skyWindow(apps,"test","A"),{status:"unique",windowId:1})
check(skyWindow(apps,"test","a").status,"check-window")
check(skyWindow([{id:"test"}],"test").status,"not-open")
check(skyWindow([{id:"test"}],"test","A").status,"check-title")
const host="www.naver.com", url="https://"+host+"/"
const guide=readFileSync(new URL("../plugins/skydive/skills/skydive/references/computer74.md",import.meta.url),"utf8")
const request=guide.match(/await cua\.createBrowserTab\("([^"]+)", "([^"]+)", \{sessionName:"([^"]+)"\}\)/)
check(request?.slice(1,3),["chrome",url])
check(guide.includes("await navTab.markDeliverable()"),true)
check(skyPage({url},host,"네이버 검색","검색"),"matched")
check(skyPage({url},host,"loading","검색"),"check-page")
for(const link of ["http://www.naver.com/","https://www.naver.com.bad.example/","https://user@www.naver.com/","https://www.naver.com:8443/"])
  check(skyPage({url:link},host,"검색","검색"),"check-address")

const line="[12] 찾기", focus="[14] 편집 [focused]", menu="[2] Expand"
let calls=[],failRead=false,failWrite=false
const mock={
  async getAXState(){if(failRead) throw Error("lost"); return [line,focus,menu,"[4] 7"].join("\n")},
  async getScreenshot(){return [{id:"main",width:500,height:100},{id:"menu",width:60,height:50}]},
}
for (const method of ["click","pressKey","typeText","performSecondaryAction","scroll","drag"])
  mock[method]=async(...args)=>{calls.push([method,...args]);if(failWrite)throw Error("sent?")}
const click={kind:"click",index:12,line}
const create=(mode="act")=>skyDesk(mock,{office:true,mode})
assert.throws(()=>skyDesk(mock),/scope/)
assert.throws(()=>skyDesk(mock,{office:true,monitor:1}),/scope/)
const reader=create("read")
await reject(reader.act((await reader.see()).token,click),/read-only/)
const step=create("step")
const once=await step.act((await step.see()).token,click)
await reject(step.act(once.token,click),/read-only/)
check(calls,[["click",12]])
const d=create()
let a=await d.see("찾기")
check(a.excerpt,line)
let next=await d.act(a.token,click,"편집")
check([next.status,next.excerpt],["verify",focus])
await reject(d.act(a.token,click),/observe/)
for(const [op,re,pic] of [
  [{...click,index:4},/element/],[{kind:"click",index:7,line:"[4] 7"},/element/],
  [{kind:"type",text:"A",focus:line},/focus/],
  [{kind:"type",text:"A\n",focus},/focus/],
  [{kind:"key",key:"Win+r"},/key/],[{kind:"key",key:"Super_L+x"},/key/],
  [{kind:"point",at:[1,1]},/region/,true],
  [{kind:"point",region:"menu",at:[60,3]},/point/,true],
  [{kind:"expand",line,index:12},/action/],[click,/element/,true]]){
  await reject(d.act((await d.see("",pic)).token,op),re)
}
check(calls.length,2)
const regionSnapshot=await d.see("",true)
regionSnapshot.regions[0].width=999
await reject(d.act(regionSnapshot.token,{kind:"point",region:"main",at:[501,1]}),/point/)
for(const [op,expected,pic] of [
  [{kind:"type",text:"한글",focus},["typeText","한글"]],
  [{kind:"key",key:"Return"},["pressKey","Return"]],
  [{kind:"expand",line:menu,index:2},["performSecondaryAction",2,"Expand"]],
  [{kind:"point",region:"menu",at:[4,5]},["click",[4,5],{screenshotId:"menu"}],true],
  [{kind:"scroll",region:"main",at:[9,9],direction:"down",pixels:200},["scroll",[9,9],"down",{screenshotId:"main",pixels:200}],true],
  [{kind:"drag",region:"main",at:[9,9],to:[2,3]},["drag",[9,9],[2,3],{screenshotId:"main"}],true]]){
  next=await d.act((await d.see("",pic)).token,op)
  check(calls.at(-1),expected)
}
let pending=d.act(next.token,click)
await reject(d.act(next.token,click),/busy/)
await pending
d.stop()
await reject(d.see(),/stopped/)
for(const isRead of [true,false]){
  const lost=create(), token=(await lost.see()).token, start=calls.length
  failRead=isRead; failWrite=!isRead
  await reject(lost.act(token,click),/lost|sent/)
  failRead=failWrite=false
  const obs=await lost.see()
  check(obs.uncertain,true)
  await reject(lost.act(obs.token,click),/read-only/)
  check(calls.length-start,1)
}
console.log("Browser & Windows simulation:",total,"checks passed")
total=0
const ok={directRequest:true,allowed:true,windowUnique:true,displayOK:true,patientVerified:true,
  exactUnique:true,secondIdentifierVerified:true,encounterVerified:true,clinicianSpecified:true,
  contentVerified:true,duplicatePossible:false,confirmedNow:true,autosave:false}
check(clinicalStep("draft"),"draft-only")
check(clinicalStep("read"),"check-scope")
for(const op of ["select","navigate","read","enter","save","order"]){
  check(clinicalStep(op,ok),"one-step-then-verify")
  for(const flag of ["patientChanged","stopped","windowChanged"])
    check(clinicalStep(op,{...ok,[flag]:true}),"reset")
  check(clinicalStep(op,{...ok,confirmedNow:false}),"confirm-action")
  check(clinicalStep(op,{...ok,windowUnique:false}),"check-window")
  check(clinicalStep(op,{...ok,outcomeUnknown:true}),"hold")
}
for(const [op,override,result] of [
  ["select",{exactUnique:false},"disambiguate"],["select",{alreadySelected:true},"verify-selection"],
  ["read",{authentication:true},"handoff"],
  ["navigate",{patientVerified:false},"check-patient"],["sign",{},"handoff"],
  ["order",{clinicianSpecified:false},"review-content"],["order",{duplicatePossible:true},"check-existing"],
  ["enter",{autosave:true},"review-save"],["save",{secondIdentifierVerified:false},"check-encounter"],
  ["save",{encounterVerified:false},"check-encounter"],["enter",{contentVerified:false},"review-content"]
]) check(clinicalStep(op,{...ok,...override}),result)
console.log("Synthetic clinical workflow:",total,"checks passed")
