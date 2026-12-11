const MODEL="@cf/zai-org/glm-4.7-flash";
const VIDEO="runwayml/gen-4.5";
const APP="https://raw.githubusercontent.com/GameRax-Games/Brain-X-AI/main/index.html";
const SUPABASE="https://uqzpeolvxgchuyejuytc.supabase.co";
const SYSTEM="You are Brain-X AI, a friendly and capable assistant. Reply in the user's language, including English, Urdu or Roman Urdu. For maths and science, explain steps clearly, show units and check arithmetic. Use the calculate tool whenever exact arithmetic matters. Be honest when uncertain. Never invent searches or actions. Keep examples age-appropriate.";
const TOOLS=[{type:"function",function:{name:"calculate",description:"Evaluate arithmetic and common math expressions exactly. Use this for any numerical calculation.",parameters:{type:"object",properties:{expression:{type:"string",description:"Arithmetic expression, e.g. (872349*721) or sqrt(144)."}},required:["expression"]}}}];
const json=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:{"content-type":"application/json; charset=utf-8","cache-control":"no-store"}});
async function userFor(req){
 const h=req.headers.get("Authorization")||"";
 const token=h.startsWith("Bearer ")?h.slice(7):"";
 const key=req.headers.get("apikey")||"";
 if(!token||!key)return null;
 const r=await fetch(SUPABASE+"/auth/v1/user",{headers:{apikey:key,Authorization:"Bearer "+token}});
 if(!r.ok)return null;
 const u=await r.json();return u&&u.id?u:null;
}
function calculate(input){
 const s=String(input||"").replace(/[×]/g,"*").replace(/[÷]/g,"/").replace(/[−]/g,"-").replace(/\s+/g,"");
 if(!s||s.length>160)throw Error("Empty or overly long expression.");
 const t=s.match(/(?:\d+(?:\.\d*)?|\.\d+)|[a-z]+|[()+\-*/^%,]/gi)||[];
 if(t.join("")!==s)throw Error("Unsupported characters in expression.");
 let i=0;const peek=()=>t[i],take=()=>t[i++];
 const f={sqrt:Math.sqrt,sin:Math.sin,cos:Math.cos,tan:Math.tan,abs:Math.abs,log:Math.log10,ln:Math.log,floor:Math.floor,ceil:Math.ceil,round:Math.round};
 function expr(){let v=term();while(peek()==="+"||peek()==="-"){const o=take(),r=term();v=o==="+"?v+r:v-r;}return v;}
 function term(){let v=unary();while(peek()==="*"||peek()==="/"||peek()==="%"){const o=take(),r=unary();if((o==="/"||o==="%")&&r===0)throw Error("Division by zero.");v=o==="*"?v*r:o==="/"?v/r:v%r;}return v;}
 function unary(){if(peek()==="+"){take();return unary();}if(peek()==="-"){take();return -unary();}return power();}
 function power(){let v=primary();if(peek()==="^"){take();v=Math.pow(v,unary());}return v;}
 function primary(){const x=take();if(x==="("){const v=expr();if(take()!==")")throw Error("Missing closing bracket.");return v;}if(x===undefined)throw Error("Incomplete expression.");if(/^(?:\d|\.)/.test(x))return Number(x);if(x==="pi")return Math.PI;if(x==="e")return Math.E;if(f[x]&&peek()==="("){take();const v=expr();if(take()!==")")throw Error("Missing function bracket.");return f[x](v);}throw Error("Unsupported value or function: "+x);}
 const v=expr();if(i!==t.length||!Number.isFinite(v)||Math.abs(v)>1e100)throw Error("Invalid expression or result out of range.");return Number(v.toPrecision(12));
}
async function answer(env,incoming){
 const messages=[{role:"system",content:SYSTEM},...incoming];
 let result=await env.AI.run(MODEL,{messages,tools:TOOLS,max_tokens:1500,temperature:0.25});
 for(let round=0;round<3;round++){
  const msg=result?.choices?.[0]?.message||{};
  const calls=msg.tool_calls||[];
  if(!calls.length){
   const text=msg.content||result?.response||result?.output_text;
   return text||"I couldn't produce a complete answer. Please try again or ask me to continue.";
  }
  messages.push({role:"assistant",content:msg.content||"",tool_calls:calls});
  for(const call of calls){
   const fn=call.function||{};let output;
   try{const args=typeof fn.arguments==="string"?JSON.parse(fn.arguments):(fn.arguments||{});output=String(calculate(args.expression));}
   catch(e){output="Calculation error: "+e.message;}
   messages.push({role:"tool",tool_call_id:call.id,name:fn.name||"calculate",content:output});
  }
  result=await env.AI.run(MODEL,{messages,tools:TOOLS,max_tokens:1500,temperature:0.2});
 }
 return result?.choices?.[0]?.message?.content||"I couldn't complete that calculation. Please rephrase it.";
}
export default {async fetch(req,env){
 const url=new URL(req.url);
 if(url.pathname==="/api/health")return json({ok:true,ai:!!env.AI,model:MODEL,features:["chat","calculator","video-generation"]});
 if(url.pathname==="/api/chat"&&req.method==="POST"){
  if(!await userFor(req))return json({error:"Please sign in again."},401);
  if(!env.AI)return json({error:"AI binding is not configured."},503);
  let body;try{body=await req.json()}catch{return json({error:"Invalid request."},400)}
  const incoming=Array.isArray(body.messages)?body.messages.slice(-16).filter(m=>m&&["user","assistant"].includes(m.role)&&typeof m.content==="string"&&m.content.length<=6000):[];
  if(!incoming.length||incoming[incoming.length-1].role!=="user")return json({error:"Send a message first."},400);
  try{return json({reply:await answer(env,incoming),model:MODEL});}
  catch(e){console.error("Brain-X chat failed",e);return json({error:"Brain-X could not complete this answer. Please retry."},502);}
 }
 if(url.pathname==="/api/video"&&req.method==="POST"){
  if(!await userFor(req))return json({error:"Please sign in again."},401);
  if(!env.AI)return json({error:"AI binding is not configured."},503);
  let body;try{body=await req.json()}catch{return json({error:"Invalid request."},400)}
  const prompt=String(body.prompt||"").trim();
  if(prompt.length<8||prompt.length>1800)return json({error:"Video prompt must be 8-1,800 characters."},400);
  try{
   const out=await env.AI.run(VIDEO,{prompt,duration:5,ratio:"1280:720"});
   if(out instanceof Response)return new Response(out.body,{headers:{"content-type":out.headers.get("content-type")||"video/mp4","cache-control":"no-store"}});
   if(typeof ReadableStream!=="undefined"&&out instanceof ReadableStream)return new Response(out,{headers:{"content-type":"video/mp4","content-disposition":"attachment; filename=brainx-video.mp4"}});
   if(out instanceof ArrayBuffer||ArrayBuffer.isView(out))return new Response(out,{headers:{"content-type":"video/mp4","content-disposition":"attachment; filename=brainx-video.mp4"}});
   if(typeof ReadableStream!=="undefined"&&out?.video instanceof ReadableStream)return new Response(out.video,{headers:{"content-type":"video/mp4","content-disposition":"attachment; filename=brainx-video.mp4"}});
   if(out?.url||out?.video_url)return json({url:out.url||out.video_url});
   if(typeof out?.video==="string"&&out.video.length>1000){const b=Uint8Array.from(atob(out.video),c=>c.charCodeAt(0));return new Response(b,{headers:{"content-type":"video/mp4","content-disposition":"attachment; filename=brainx-video.mp4"}});}
   return json({error:"Video model returned an unsupported result. Verify model access in Cloudflare."},502);
  }catch(e){console.error("Video generation failed",e);return json({error:"Video generation is unavailable for this account or model right now."},502);}
 }
 if(url.pathname.startsWith("/api/"))return json({error:"Not found"},404);
 if(req.method!=="GET"&&req.method!=="HEAD")return new Response("Method not allowed",{status:405});
 return fetch(APP);
}};