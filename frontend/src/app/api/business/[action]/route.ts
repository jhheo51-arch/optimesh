import {handle} from '@/lib/server';
export const runtime='nodejs';export const dynamic='force-dynamic';
export async function POST(r:Request,{params}:{params:Promise<{action:string}>}) {return handle(r,(await params).action);}
