// Brain-X API gateway. No hosted LLM or video-model APIs are called here.
const APP="https://raw.githubusercontent.com/GameRax-Games/Brain-X-AI/main/index.html";
const SUPABASE="https://uqzpeolvxgchuyejuytc.supabase.co";
const json=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:{"Content-Type":"application/json; charset=utf-8","Cache-Control":"no-store"}});
async function authenticate(request){
 const header=request.headers.get("Authorization")||"";
 const token=header.startsWith("Bearer ")?header.slice(7):"";
 const apiKey=request.headers.get("apikey")||"";
 if(!token||!apiKey)return null;
 const response=await fetch(SUPABASE+"/auth/v1/user",{headers:{"apikey":apiKey,"Authorization":"Bearer "+token}});
 if(!response.ok)return null;
 const user=await response.json();
 return user&&user.id?user:null;
}
export default {async fetch(request){
 const url=new URL(request.url);
 if(request.method==="OPTIONS")return new Response(null,{status:204});
 if(url.pathname==="/api/health")return json({ok:true,product:"Brain-X AI",inference:"self-hosted-only",textModel:{name:"Brain-X Transformer",checkpointInstalled:false,ready:false},videoModel:{name:"Brain-X Video Diffusion",checkpointInstalled:false,ready:false},thirdPartyModelApis:false});
 if(url.pathname==="/api/chat"&&request.method==="POST"){
  if(!await authenticate(request))return json({error:"Please sign in again."},401);
  return json({error:"Brain-X's own language model has not been trained and installed yet. No third-party AI model is being used. See TRAINING_FROM_SCRATCH.md in the GitHub repository."},503);
 }
 if(url.pathname==="/api/video"&&request.method==="POST"){
  if(!await authenticate(request))return json({error:"Please sign in again."},401);
  return json({error:"Brain-X's own video diffusion model has not been trained and installed yet. No external video model is being used."},503);
 }
 if(url.pathname.startsWith("/api/"))return json({error:"Not found"},404);
 if(request.method!=="GET"&&request.method!=="HEAD")return new Response("Method not allowed",{status:405});
 return fetch(APP);
}};
