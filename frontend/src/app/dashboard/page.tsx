import {Workbench} from '@/components/workbench';
export default async function Dashboard({searchParams}:{searchParams:Promise<{demo?:string}>}){const params=await searchParams;return <Workbench demo={params.demo==='1'}/>;}
