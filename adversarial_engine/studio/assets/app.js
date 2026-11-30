"use strict";
const $=id=>document.getElementById(id);
let config=null;
const active=new Map();
const notice=message=>{$("notice").textContent=message;};
function element(tag,text){const node=document.createElement(tag);node.textContent=text;return node;}
async function api(path,body){
  const options=body===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json","X-Studio-Token":config.token},body};
  const response=await fetch(path,{...options,cache:"no-store"});
  const data=await response.json();
  if(!response.ok)throw new Error(data.error||"Request failed");
  return data;
}
function view(id){
  document.querySelectorAll(".view").forEach(s=>s.hidden=s.id!==id);
  document.querySelectorAll("[data-view]").forEach(b=>{if(b.dataset.view===id)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current");});
}
function fields(){
  const capability=config.capabilities.find(c=>c.operation===$("operation").value);
  $("backend").replaceChildren(...capability.backends.map(b=>{const option=element("option",b);option.value=b;option.disabled=b==="native"&&!config.native_available;return option;}));
  $("parameters").replaceChildren();
  for(const field of capability.fields){
    const label=element("label",field.name);
    const input=element("input","");
    input.type="text";input.inputMode="numeric";input.required=true;input.value=field.default;input.dataset.name=field.name;input.dataset.min=field.min;input.dataset.max=field.max;
    label.append(input,element("small",field.min+" – "+field.max));$("parameters").append(label);
  }
}
function selectOperation(op){$("operation").value=op;fields();view("experiments");$("operation").focus();}
function requestBody(){
  const pairs=[];
  for(const input of $("parameters").querySelectorAll("input")){
    if(!/^(0|[1-9][0-9]{0,19})$/.test(input.value))throw new Error("Enter a canonical nonnegative integer.");
    const value=BigInt(input.value);
    if(value<BigInt(input.dataset.min)||value>BigInt(input.dataset.max))throw new Error("Parameter outside allowed range.");
    pairs.push(JSON.stringify(input.dataset.name)+":"+input.value);
  }
  return '{"schema":1,"operation":'+JSON.stringify($("operation").value)+',"backend":'+JSON.stringify($("backend").value)+',"parameters":{'+pairs.join(",")+'}}';
}
function renderResult(result){
  $("result-meta").textContent=result.kind+" · "+result.backend+" · "+result.verification+" · SHA-256 "+result.digest;
  $("result").textContent=result.text;
}
function jobRow(id,op){
  const row=element("div","");row.className="job";
  const label=element("span",op+" · queued");
  const cancel=element("button","Cancel");
  cancel.onclick=async()=>{try{await api("/api/cancel",JSON.stringify({id}));}catch(e){notice(e.message);}};
  const show=element("button","View result");show.disabled=true;
  row.append(label,cancel,show);$("jobs").prepend(row);
  active.set(id,{row,label,cancel,show,op});
  poll(id);
}
async function poll(id){
  const j=active.get(id);if(!j)return;
  try{
    const state=await api("/api/jobs/"+id);
    j.label.textContent=j.op+" · "+state.status+(state.error?" · "+state.error:"");
    if(["completed","failed","cancelled"].includes(state.status)){
      j.cancel.disabled=true;active.delete(id);
      if(state.result){j.show.disabled=false;j.show.onclick=()=>renderResult(state.result);renderResult(state.result);}
      if(state.record_id)await records();
      while($("jobs").children.length>16)$("jobs").lastElementChild.remove();
    }else setTimeout(()=>poll(id),350);
  }catch(e){j.label.textContent=j.op+" · "+e.message;j.cancel.disabled=true;active.delete(id);}
}
async function benchmark(){
  try{
    const data=await api("/api/benchmarks");const rows=$("benchmark-rows");rows.replaceChildren();
    const context=$("chart").getContext("2d");context.clearRect(0,0,640,250);context.font="13px system-ui";context.fillStyle="#e9f1f6";
    data.cases.forEach((c,i)=>{
      const s=c.timings.native_kernel.serial.median_ns,f=c.timings.native_kernel.summary.median_ns;
      const row=element("tr","");[c.case,(s/1e6).toFixed(4),(f/1e6).toFixed(4),(s/f).toFixed(2)+"×"].forEach(t=>row.append(element("td",t)));rows.append(row);
      context.fillStyle="#e9f1f6";context.fillText(c.case,4,23+i*38);context.fillStyle="#77dec3";context.fillRect(165,9+i*38,Math.min(400,80*s/f),20);context.fillStyle="#e9f1f6";context.fillText((s/f).toFixed(2)+"×",570,23+i*38);
    });
  }catch(e){notice(e.message);}
}
async function records(){
  try{
    const data=await api("/api/records");$("records").replaceChildren();
    const selects=[$("compare-left"),$("compare-right")];const old=selects.map(s=>s.value);
    selects.forEach(s=>s.replaceChildren());
    for(const meta of data.records){
      const request=JSON.parse(meta.request_json);
      const label=request.operation+" · "+meta.backend+" · "+meta.finished_utc+" · "+meta.id.slice(0,8);
      const row=element("div","");row.className="job";row.append(element("span",label));
      const show=element("button","Open");show.onclick=async()=>{try{const r=await api("/api/records/"+meta.id);renderResult({...r.metadata,digest:r.metadata.data_sha256,text:r.text});}catch(e){notice(e.message);}};
      const rerun=element("button","Rerun");rerun.onclick=async()=>{try{const r=await api("/api/rerun",JSON.stringify({id:meta.id}));jobRow(r.id,r.operation);notice("New experiment accepted.");}catch(e){notice(e.message);}};
      row.append(show,rerun);$("records").append(row);
      selects.forEach(s=>{const o=element("option",label);o.value=meta.id;s.append(o);});
    }
    if(!data.records.length)$("records").append(element("p","No completed experiments yet."));
    selects.forEach((s,i)=>{if([...s.options].some(o=>o.value===old[i]))s.value=old[i];});
  }catch(e){notice(e.message);}
}
async function compare(){
  $("left-result").textContent="";$("right-result").textContent="";
  try{
    const left=$("compare-left").value,right=$("compare-right").value;
    if(!left||!right)throw new Error("Select two saved records.");
    const c=await api("/api/compare/"+left+"/"+right);
    if(!c.compatible){$("compare-status").textContent="Incompatible: "+c.reason;return;}
    const a=await api("/api/records/"+left),b=await api("/api/records/"+right);
    $("compare-status").textContent=(c.identical?"Identical exact report bytes. ":"Different report bytes. ")+c.note;
    $("left-result").textContent=a.text;$("right-result").textContent=b.text;
  }catch(e){$("compare-status").textContent=e.message;}
}
async function init(){
  try{
    config=await api("/api/config");
    $("operation").replaceChildren(...config.capabilities.map(c=>{const option=element("option",c.operation);option.value=c.operation;return option;}));
    fields();$("operation").onchange=fields;
    for(const c of config.capabilities){const b=element("button",c.operation);b.onclick=()=>selectOperation(c.operation);$("capabilities").append(b);}
    $("backend-status").textContent=config.native_available?"Native backend configured; exact checks required.":"Python available. Native backend not configured.";
    document.querySelectorAll("[data-view]").forEach(b=>b.onclick=()=>view(b.dataset.view));
    document.querySelectorAll("[data-operation]").forEach(b=>b.onclick=()=>selectOperation(b.dataset.operation));
    $("load-benchmarks").onclick=benchmark;
    $("refresh-records").onclick=records;$("compare").onclick=compare;
    await records();
    $("run-form").onsubmit=async e=>{e.preventDefault();try{const op=$("operation").value;const r=await api("/api/jobs",requestBody());jobRow(r.id,op);notice("Job accepted.");}catch(error){notice(error.message);}};
  }catch(e){notice("Studio initialization failed: "+e.message);}
}
init();
