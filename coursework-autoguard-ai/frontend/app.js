const fields = ["engine_temperature","oil_pressure","rpm","vibration","coolant_temperature","battery_voltage"];
const units = {engine_temperature:"°C",oil_pressure:" PSI",rpm:" RPM",vibration:"",coolant_temperature:"°C",battery_voltage:" V"};
const labels = {engine_temperature:"Engine temperature",oil_pressure:"Oil pressure",rpm:"Engine speed",vibration:"Vibration",coolant_temperature:"Coolant temperature",battery_voltage:"Battery voltage"};
const $ = id => document.getElementById(id);
let lastResult = null;
const inputRanges = {
  engine_temperature: [-50,250,"°C"],
  oil_pressure: [0,200,"PSI"],
  rpm: [0,15000,"RPM"],
  vibration: [0,30,""],
  coolant_temperature: [-50,250,"°C"],
  battery_voltage: [0,30,"V"]
};
let chatHistory = [];

function readInputs(){ const v={}; fields.forEach(k=>v[k]=$(k).value.trim()===""?NaN:Number($(k).value)); return v; }
function validateInputs(v){
  const problems=[];
  fields.forEach(k=>{
    const input=$(k), error=$("error_"+k), [min,max,unit]=inputRanges[k];
    let message="";
    if(input.value.trim()==="") message=`${labels[k]} is required.`;
    else if(!Number.isFinite(v[k])) message=`Enter a valid number for ${labels[k].toLowerCase()}.`;
    else if(v[k]<min || v[k]>max) message=`Enter ${labels[k].toLowerCase()} between ${min.toLocaleString()} and ${max.toLocaleString()}${unit ? " "+unit : ""}.`;
    if(error) error.textContent=message;
    input.classList.toggle("input-invalid",!!message);
    if(message) problems.push(message);
  });
  const summary=$("validationSummary");
  if(summary){summary.textContent=problems.join(" ");summary.classList.toggle("hidden",problems.length===0);}
  return problems.length===0;
}
function fillInputs(v){ fields.forEach(k=>$(k).value=v[k]); validateInputs(v); updateTelemetry(v); }
function updateTelemetry(v){
  $("telemetry").innerHTML = fields.map(k=>`<div class="telemetry-item"><span>${labels[k]}</span><b>${Number(v[k]).toLocaleString(undefined,{maximumFractionDigits:1})}${units[k]}</b></div>`).join("");
}
function highlight(fault){
  document.querySelectorAll(".part,#part-cooling").forEach(el=>el.classList.remove("highlight"));
  let id = null;
  if(fault==="Overheating") id="part-engine";
  if(fault==="Low oil pressure") id="part-oil";
  if(fault==="Engine misfire") id="part-misfire";
  if(fault==="Cooling system fault") id="part-cooling";
  if(id) $(id).classList.add("highlight");
  $("highlightText").textContent = id ? `Highlighted: ${fault}` : "No component highlighted";
}
function renderReport(r){
  const risk=r.risk_agent;
  $("statusValue").textContent=r.overall_status;
  $("statusFoot").textContent=r.sensor_agent.alerts.length ? `${r.sensor_agent.alerts.length} sensor alert(s) need review` : "No out-of-range sensor alerts";
  $("riskValue").textContent=risk.risk_score;
  $("riskBar").style.width=risk.risk_score+"%";
  $("riskBar").style.background=risk.risk_score>=60?"#ff737b":risk.risk_score>=30?"#ffbf69":"#4bd5a0";
  $("faultValue").textContent=r.diagnosis_agent.fault;
  highlight(r.diagnosis_agent.fault);
  $("reportEmpty").classList.add("hidden");
  $("report").classList.remove("hidden");
  const advice=r.maintenance_agent.recommendations.map(x=>`<li>${x}</li>`).join("");
  const agentRows=r.agents.map(a=>`<div class="agent-result"><b>${a.name}</b>${formatAgent(a.result)}</div>`).join("");
  $("report").innerHTML=`<div class="report-summary"><b>${r.overall_status} · ${risk.risk_level} risk</b><br>Likely condition: ${r.diagnosis_agent.fault} · Model score: ${r.diagnosis_agent.model_score}%</div><b style="font-size:11px">Recommended actions</b><ul class="recommendations">${advice}</ul>${agentRows}<p style="font-size:9px;color:#71869a;margin-top:9px">${r.model_note}</p>`;
}
function formatAgent(x){
  if(x.alerts) return x.alerts.length ? x.alerts.join(" ") : "All monitored readings are within the configured demo ranges.";
  if(x.recommendations) return x.recommendations.join(" ");
  if(x.fault) return `Likely fault: ${x.fault}; model score ${x.model_score}%.`;
  if(x.risk_level) return `Risk score: ${x.risk_score}/100 (${x.risk_level}).`;
  return x.status || JSON.stringify(x);
}
async function analyse(v){
  if(!validateInputs(v)) return;
  $("analyseBtn").disabled=true; $("analyseBtn").textContent="Analysing…";
  try{
    const res=await fetch("/api/analyse",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(v)});
    const data=await res.json(); if(!res.ok) throw new Error(data.detail || "Analysis failed");
    lastResult=data; updateTelemetry(v); renderReport(data);
  }catch(e){alert(e.message);}
  finally{$("analyseBtn").disabled=false;$("analyseBtn").innerHTML='Run AI diagnostic <span>→</span>';}
}
$("analyseBtn").addEventListener("click",()=>analyse(readInputs()));
$("scenario").addEventListener("change",async e=>{
  try{const res=await fetch(`/api/scenario/${e.target.value}`);const v=await res.json();fillInputs(v);analyse(v);}
  catch(err){alert("Could not load scenario: "+err.message);}
});
$("resetBtn").addEventListener("click",async()=>{
  $("scenario").value="normal";const res=await fetch("/api/sample");const v=await res.json();fillInputs(v);analyse(v);
});
$("csvFile").addEventListener("change",async e=>{
  const file=e.target.files[0];if(!file)return;
  const fd=new FormData();fd.append("file",file);
  try{const res=await fetch("/api/upload-csv",{method:"POST",body:fd});const data=await res.json();if(!res.ok)throw new Error(data.detail||"CSV upload failed");lastResult=data;renderReport(data);updateTelemetry(data.sensors);fillInputs(data.sensors);}
  catch(err){alert(err.message);}finally{e.target.value="";}
});

function addChatBubble(role, content){
  const row=document.createElement("div");
  row.className=`chat-row ${role==="user"?"chat-row-user":"chat-row-ai"}`;
  const avatar=document.createElement("div");
  avatar.className="chat-avatar";
  avatar.textContent=role==="user"?"Y":"✧";
  const bubble=document.createElement("div");
  bubble.className="chat-bubble";
  bubble.textContent=content;
  row.append(avatar,bubble);
  $("chatMessages").appendChild(row);
  $("chatMessages").scrollTop=$("chatMessages").scrollHeight;
  return row;
}
function showChatError(message){
  const el=$("chatError");
  el.textContent=message;
  el.classList.remove("hidden");
}
function hideChatError(){ $("chatError").classList.add("hidden"); }
function resizeChatInput(){
  const input=$("chatInput");
  input.style.height="auto";
  input.style.height=Math.min(Math.max(input.scrollHeight,92),180)+"px";
}
function insertSuggestedQuestion(question){
  const input=$("chatInput");
  input.value=question.trim();
  resizeChatInput();
  hideChatError();
  input.focus();
  input.setSelectionRange(input.value.length,input.value.length);
}
let chatSending=false;
async function sendChatMessage(message){
  const clean=message.trim();
  if(!clean || chatSending) return;
  hideChatError();
  chatSending=true;
  $("chatSend").disabled=true;
  $("chatSend").textContent="…";
  const thinking=document.createElement("div");
  thinking.className="chat-thinking";
  thinking.textContent="AutoGuard AI is thinking…";
  $("chatMessages").appendChild(thinking);
  $("chatMessages").scrollTop=$("chatMessages").scrollHeight;
  try{
    const outgoing=[...chatHistory,{role:"user",content:clean}].slice(-20);
    const response=await fetch("/api/chat",{
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({messages:outgoing,diagnostic:lastResult})
    });
    let data;
    try{ data=await response.json(); }
    catch(_){ throw new Error(`The server returned an unreadable response (HTTP ${response.status}).`); }
    if(!response.ok) throw new Error(data.detail||`The AI request failed (HTTP ${response.status}).`);
    if(!data.reply) throw new Error("The AI returned an empty reply. Please try again.");
    chatHistory=outgoing;
    chatHistory.push({role:"assistant",content:data.reply});
    $("chatWelcome").classList.add("hidden");
    addChatBubble("user",clean);
    addChatBubble("assistant",data.reply);
    // Clear only after the server has successfully returned an answer.
    if($("chatInput").value.trim()===clean){ $("chatInput").value=""; resizeChatInput(); }
  }catch(error){
    showChatError(`${error.message} Your question is still in the message box — you can retry it.`);
  }finally{
    thinking.remove();
    chatSending=false;
    $("chatSend").disabled=false;
    $("chatSend").textContent="↑";
    $("chatInput").focus();
  }
}
$("chatForm").addEventListener("submit",event=>{
  event.preventDefault();
  sendChatMessage($("chatInput").value);
});
$("chatInput").addEventListener("input",resizeChatInput);
$("chatInput").addEventListener("keydown",event=>{
  if(event.key==="Enter"&&!event.shiftKey){event.preventDefault();$("chatForm").requestSubmit();}
});
document.querySelectorAll(".prompt-chip").forEach(button=>{
  button.addEventListener("click",()=>insertSuggestedQuestion(button.textContent));
});
resizeChatInput();

(async()=>{
  try{
    const response=await fetch("/api/chat/status");
    const status=await response.json();
    $("chatStatusTag").textContent=status.configured?`CONNECTED · ${status.model}`:"API KEY NEEDED";
  }catch(error){$("chatStatusTag").textContent="CHAT STATUS UNKNOWN";}
})();

(async()=>{try{const res=await fetch("/api/sample");const v=await res.json();fillInputs(v);const h=await fetch("/api/health");const info=await h.json();console.log("AutoGuard API online. Demo model holdout accuracy:",info.demo_model_accuracy+"%");}catch(e){console.error(e);}})();

/* Explicit sidebar navigation: keep every section reachable and highlight the active link. */
document.querySelectorAll(".sidebar .nav").forEach(link=>{
  link.addEventListener("click",event=>{
    const target=document.querySelector(link.getAttribute("href"));
    if(!target) return;
    event.preventDefault();
    document.querySelectorAll(".sidebar .nav").forEach(item=>item.classList.remove("active"));
    link.classList.add("active");
    target.scrollIntoView({behavior:"smooth",block:"start"});
    history.replaceState(null,"",link.getAttribute("href"));
  });
});
