const APP="https://raw.githubusercontent.com/GameRax-Games/Brain-X-AI/main/index.html";
const json=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:{"content-type":"application/json","cache-control":"no-store"}});
export default {async fetch(request){
 const url=new URL(request.url);
 if(url.pathname==="/api/health")return json({ok:true,thirdPartyModelApis:false,textModelReady:false,videoModelReady:false,status:"training_required"});
 if(url.pathname==="/api/chat"&&request.method==="POST")return json({error:"Brain-X's own language model has not been trained and installed yet. No third-party model is used."},503);
 if(url.pathname==="/api/video"&&request.method==="POST")return json({error:"Brain-X's own video model has not been trained and installed yet. No external video model is used."},503);
 if(url.pathname.startsWith("/api/"))return json({error:"Not found"},404);
 return fetch(APP);
}};