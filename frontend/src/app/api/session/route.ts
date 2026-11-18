import {handle} from '@/lib/server';
export const runtime='nodejs'; export const dynamic='force-dynamic';
export const maxDuration=30;
export const GET=(r:Request)=>handle(r,'session');export const POST=GET;export const DELETE=GET;

export const PATCH=GET;
