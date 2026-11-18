// Server entrypoints only. Never import this module in a Client Component.
import {readFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {createHmac,timingSafeEqual,randomBytes} from 'node:crypto';
import {z} from 'zod';
import {Fault,appOrigin,checkOrigin,backendPath} from './security';
import {Role,Scan,Plan,ApiError,type SessionView} from './contracts';
import {checkSessionKey,sealSession,unsealSession} from './session-cookie';
type Session=SessionView & {token:string};
const state=globalThis as typeof globalThis & {optimeshSessions?:Map<string,Session>;optimeshLogins?:number[]};
export const sessions=state.optimeshSessions??=new Map<string,Session>();
export function publicSession(s:Session):SessionView {return {user:s.user,role:s.role,mode:s.mode,workspaces:s.workspaces,expires:s.expires};}
export function getSession(id:string) {if(id.startsWith('p1_'))return unsealSession(id);const s=sessions.get(id); if(s && s.expires>Date.now()) return s; sessions.delete(id);}
function registeredConnections(s?:Session){if(!s||s.mode==='local')return [];const list=z.array(z.object({owner_id:z.uuid(),workspace_id:z.uuid(),provider:z.enum(['github','supabase','notion']),label:z.string().min(1).max(80)}).strict()).max(500).parse(JSON.parse(process.env.OPTIMESH_REGISTERED_CONNECTIONS||'[]'));return list.filter(c=>c.owner_id===s.user).map(({owner_id,...c})=>c);}
function sessionId(r:Request) {return /(?:^|;\s*)optimesh_session=([A-Za-z0-9_-]+)/.exec(r.headers.get('cookie')||'')?.[1]||'';}
function localMode() {return process.env.OPTIMESH_LOCAL_DEMO==='1';}
function backendBase() {const raw=process.env.OPTIMESH_BACKEND_URL;if(!raw) throw new Fault(503,'backend_unconfigured');const u=new URL(raw);if(u.username||u.password||u.search||u.hash||u.pathname!=='/') throw new Fault(503,'setup_required'); if(localMode()){if(u.protocol!=='http:'||u.hostname!=='127.0.0.1') throw new Fault(503,'setup_required');}else if(u.protocol!=='https:') throw new Fault(503,'setup_required');return u.origin;}
function localAllowed() {const u=appOrigin(); if(u.protocol!=='http:'||u.hostname!=='127.0.0.1'||process.env.NODE_ENV==='production'&&process.env.OPTIMESH_ALLOW_LOCAL_PRODUCTION_BUILD!=='1') throw new Fault(403,'local_loopback_required');backendBase();}
function supabaseConfig() {const raw=process.env.OPTIMESH_SUPABASE_URL,key=process.env.OPTIMESH_SUPABASE_PUBLISHABLE_KEY;if(!raw||!key) throw new Fault(503,'supabase_unconfigured');const u=new URL(raw);if(u.protocol!=='https:'||u.username||u.password||u.pathname!=='/'||u.search||u.hash) throw new Fault(503,'setup_required');return {url:u.origin,key};}
function configured() {try{appOrigin();backendBase(); if(localMode()){localAllowed();if(!process.env.OPTIMESH_LOCAL_DATA_DIR) return false;}else{supabaseConfig();checkSessionKey();if(appOrigin().protocol!=='https:')return false;}return true;}catch{return false;}}
function reply(body:unknown,status=200,headers:Record<string,string>={}) {return Response.json(body,{status,headers:{'Cache-Control':'no-store',...headers}});}
function cookie(id:string,seconds:number) {return `optimesh_session=${id}; Path=/; HttpOnly; SameSite=Strict; Max-Age=${seconds}${appOrigin().protocol==='https:'?'; Secure':''}`;}
async function body(r:Request) {if(!r.headers.get('content-type')?.startsWith('application/json'))throw new Fault(415,'json_required');const reader=r.body?.getReader();if(!reader) throw new Fault(422,'invalid_request');let bytes=0,text='';const decoder=new TextDecoder();while(true){const {value,done}=await reader.read();if(done)break;bytes+=value.length;if(bytes>32768){await reader.cancel();throw new Fault(413,'request_too_large');}text+=decoder.decode(value,{stream:true});}return JSON.parse(text+decoder.decode());}
async function boundedFetch(url:string,init:RequestInit) {return fetch(url,{...init,redirect:'error',cache:'no-store',signal:AbortSignal.timeout(15000)});}
async function localSession(role?:SessionView['role']):Promise<Session> {localAllowed();const dir=resolve(process.env.OPTIMESH_LOCAL_DATA_DIR||'');if(!process.env.OPTIMESH_LOCAL_DATA_DIR)throw new Fault(503,'setup_required');
 const entries=JSON.parse(await readFile(join(dir,'identities.json'),'utf8'));const entry=z.object({label:z.literal('admin'),user_id:z.uuid(),workspace_id:z.uuid(),role:z.literal('ADMIN')}).parse(entries.find((e:{label:string})=>e.label==='admin'));
 // Ignore token_file in identities; only fixed server-configured filenames can be opened.
 const token=(await readFile(join(dir,'admin.jwt'),'utf8')).trim(),secret=(await readFile(join(dir,'auth.key'),'utf8')).trim();const parts=token.split('.');if(parts.length!==3)throw new Fault(401,'invalid_identity');
 const expected=createHmac('sha256',secret).update(parts[0]+'.'+parts[1]).digest(),sig=Buffer.from(parts[2],'base64url');if(expected.length!==sig.length||!timingSafeEqual(expected,sig))throw new Fault(401,'invalid_identity');
 const claims=JSON.parse(Buffer.from(parts[1],'base64url').toString());if(claims.sub!==entry.user_id||claims.app_metadata?.optimesh_role!==entry.role||typeof claims.exp!=='number'||claims.exp*1000<=Date.now())throw new Fault(401,'login_required');
 if(role){
  const header=JSON.parse(Buffer.from(parts[0],'base64url').toString()),now=Math.floor(Date.now()/1000);
  if(header.alg!=='HS256'||secret.length<32||claims.iss!=='optimesh-local'||claims.aud!=='optimesh-local'||typeof claims.iat!=='number'||claims.iat>now||claims.nbf!==undefined&&(typeof claims.nbf!=='number'||claims.nbf>now))throw new Fault(401,'invalid_identity');
  const expires=Math.min(claims.exp,now+300),h=Buffer.from(JSON.stringify({alg:'HS256',typ:'JWT'})).toString('base64url'),c=Buffer.from(JSON.stringify({sub:entry.user_id,iss:'optimesh-local',aud:'optimesh-local',iat:now,nbf:now,exp:expires,app_metadata:{optimesh_role:role}})).toString('base64url');const raw=h+'.'+c;
  return {token:raw+'.'+createHmac('sha256',secret).update(raw).digest('base64url'),user:entry.user_id,role,mode:'local',workspaces:[entry.workspace_id],expires:expires*1000};
 }
 return {token,user:entry.user_id,role:entry.role,mode:'local',workspaces:[entry.workspace_id],expires:Math.min(claims.exp*1000,Date.now()+3600000)};}
async function login(r:Request):Promise<Session> {const b=await body(r);if(localMode()){z.object({mode:z.literal('local')}).strict().parse(b);return localSession();}const {email,password}=z.object({email:z.email().max(320),password:z.string().min(1).max(1024)}).strict().parse(b);checkSessionKey();if(appOrigin().protocol!=='https:')throw new Fault(503,'https_required');backendBase();const cfg=supabaseConfig();
 const resp=await boundedFetch(cfg.url+'/auth/v1/token?grant_type=password',{method:'POST',headers:{apikey:cfg.key,'Content-Type':'application/json'},body:JSON.stringify({email,password})});if(!resp.ok)throw new Fault(401,'login_failed');const data=await resp.json();if(typeof data.access_token!=='string')throw new Fault(401,'login_failed');
 const userResp=await boundedFetch(cfg.url+'/auth/v1/user',{headers:{apikey:cfg.key,Authorization:'Bearer '+data.access_token}});if(!userResp.ok)throw new Fault(401,'login_failed');const user=await userResp.json();const role=Role.parse(user.app_metadata?.optimesh_role),id=z.uuid().parse(user.id);const claims=JSON.parse(Buffer.from(data.access_token.split('.')[1],'base64url').toString());const exp=z.number().parse(claims.exp)*1000;if(exp<=Date.now())throw new Fault(401,'login_required');return {token:data.access_token,user:id,role,mode:'supabase',workspaces:[],expires:Math.min(exp,Date.now()+3600000)}; // Refresh token intentionally discarded; expiry requires sign-in.
}
export async function handle(r:Request,kind:string):Promise<Response> {try{
 if(r.headers.get('host')!==appOrigin().host)throw new Fault(403,'host_forbidden');
 if(r.method!=='GET'){checkOrigin(r);if(r.headers.get('x-optimesh')!=='1')throw new Fault(403,'csrf_required');}
 const id=sessionId(r),s=getSession(id);
 if(kind==='session'){
  if(r.method==='GET')return reply({configured:configured(),mode:localMode()?'local':'supabase',session:s?publicSession(s):null,connections:registeredConnections(s)});
  if(r.method==='PATCH'){
   if(!s)throw new Fault(401,'login_required');
   if(!localMode()||s.mode!=='local')throw new Fault(403,'production_role_locked');
   localAllowed();const input=z.object({role:Role}).strict().parse(await body(r));const next=await localSession(input.role);
   if(getSession(id)!==s||s.user!==next.user||s.workspaces.length!==1||s.workspaces[0]!==next.workspaces[0])throw new Fault(401,'login_required');
   const newId=randomBytes(32).toString('base64url');sessions.delete(id);sessions.set(newId,next);
   return reply({session:publicSession(next)},200,{'Set-Cookie':cookie(newId,Math.max(1,Math.floor((next.expires-Date.now())/1000)))});
  }
  if(r.method==='DELETE'){sessions.delete(id);return reply({ok:true},200,{'Set-Cookie':cookie('',0)});}
  if(r.method==='POST'){const now=Date.now();state.optimeshLogins=(state.optimeshLogins||[]).filter(t=>now-t<60000);if(state.optimeshLogins.length>=20)throw new Fault(429,'login_rate_limited');state.optimeshLogins.push(now);const next=await login(r);sessions.delete(id);for(const [k,v] of sessions)if(v.expires<=now)sessions.delete(k);if(sessions.size>=1000)throw new Fault(503,'session_capacity');let newId:string;if(next.mode==='supabase'){next.expires=Math.min(next.expires,Date.now()+600000);newId=sealSession(next);}else{newId=randomBytes(32).toString('base64url');sessions.set(newId,next);}return reply({session:publicSession(next),connections:registeredConnections(next)},200,{'Set-Cookie':cookie(newId,Math.max(1,Math.floor((next.expires-Date.now())/1000)))});}
  throw new Fault(405,'method_not_allowed');
 }
 if(r.method!=='POST')throw new Fault(405,'method_not_allowed');if(!s)throw new Fault(401,'login_required'); if(s.mode==='local')localAllowed();
 const input=await body(r);let data:unknown,path:string;
 if(kind==='scan'||kind==='plan'){const schema=kind==='scan'?z.object({workspace_id:z.uuid()}).strict():z.object({workspace_id:z.uuid(),user_prompt:z.string().trim().min(1).max(8000)}).strict();data=schema.parse(input);path=backendPath(kind);}
 else if(kind==='approve'){const b=z.object({plan_id:z.uuid(),approved_item_ids:z.array(z.string()).min(1).max(100).refine(a=>new Set(a).size===a.length)}).strict().parse(input);path=backendPath(kind,b.plan_id);data={approved_item_ids:b.approved_item_ids,actor_role:s.role};}
 else if(kind==='rollback'){const b=z.object({plan_id:z.uuid()}).strict().parse(input);path=backendPath(kind,b.plan_id);data={actor_role:s.role};}
 else throw new Fault(404,'not_found');
 const upstream=await boundedFetch(backendBase()+path,{method:'POST',headers:{Authorization:'Bearer '+s.token,'Content-Type':'application/json'},body:JSON.stringify(data)});let value:unknown;try {value=await upstream.json();}catch{throw new Fault(503,'upstream_response_invalid');}
 if(!upstream.ok){if(upstream.status===401)sessions.delete(id);const parsed=ApiError.safeParse(value);if(!parsed.success)throw new Fault(503,'upstream_response_invalid');return reply(parsed.data,[401,403,404,409,422,503].includes(upstream.status)?upstream.status:503);}
 const parsed=(kind==='scan'?Scan:Plan).safeParse(value);if(!parsed.success)throw new Fault(503,'upstream_response_invalid');return reply(parsed.data);
 }catch(e){if(e instanceof Fault)return reply({error:{code:e.code,message:e.code}},e.status);if(e instanceof z.ZodError||e instanceof SyntaxError)return reply({error:{code:'invalid_request_or_response',message:'요청 또는 서버 응답 형식을 확인하세요.'}},422);return reply({error:{code:'upstream_unavailable',message:'결과 미확정. 자동 재시도하지 않습니다. 계획 ID를 보존하고 운영자에게 확인하세요.'}},503);}}
