// Server only: encrypted, authenticated session cookie shared across Vercel instances.
import {createCipheriv,createDecipheriv,randomBytes} from 'node:crypto';
import {z} from 'zod';
import {Role,type SessionView} from './contracts';
import {Fault,appOrigin} from './security';
const Session=z.object({user:z.uuid(),role:Role,mode:z.literal('supabase'),workspaces:z.array(z.uuid()),expires:z.number(),token:z.string().min(1)}).strict();
function key(){const raw=process.env.OPTIMESH_SESSION_KEY;if(!/^[a-f0-9]{64}$/i.test(raw||''))throw new Fault(503,'session_key_required');return Buffer.from(raw!,'hex');}
export function checkSessionKey(){key();}
export function sealSession(value:SessionView&{token:string}){
 const iv=randomBytes(12),cipher=createCipheriv('aes-256-gcm',key(),iv);cipher.setAAD(Buffer.from(appOrigin().origin));
 const next={...value,expires:Math.min(value.expires,Date.now()+600000)};
 const data=Buffer.concat([cipher.update(JSON.stringify(next),'utf8'),cipher.final()]);
 const id='p1_'+Buffer.concat([iv,cipher.getAuthTag(),data]).toString('base64url');
 if(id.length>3800)throw new Fault(503,'session_too_large');return id;
}
export function unsealSession(id:string){try{const packed=Buffer.from(id.slice(3),'base64url');if(!id.startsWith('p1_')||packed.length<29)return;
 const decipher=createDecipheriv('aes-256-gcm',key(),packed.subarray(0,12));decipher.setAAD(Buffer.from(appOrigin().origin));decipher.setAuthTag(packed.subarray(12,28));
 const value=Session.parse(JSON.parse(Buffer.concat([decipher.update(packed.subarray(28)),decipher.final()]).toString('utf8')));
 if(value.expires>Date.now()&&value.expires<=Date.now()+600000)return value;
 }catch{return;}}
