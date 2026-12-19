const API='/api/v1';
export async function get<T>(path:string):Promise<T>{if(import.meta.env.VITE_DEMO_MODE==='true')return demoGet<T>(path);const res=await fetch(`${API}${path}`); if(!res.ok)throw new Error(await res.text()); return res.json();}

// GitHub Pages is static hosting, so its preview uses clearly labelled synthetic
// records instead of making requests to the developer's private local API.
async function demoGet<T>(path:string):Promise<T>{
  const [route,query='']=path.split('?'),params=new URLSearchParams(query);
  const now=Date.now(),at=(minutesAgo:number)=>new Date(now-minutesAgo*60_000).toISOString();
  const rows:Order[]=[
    {order_id:'DEMO-1048',restaurant:'Ember & Grain',partner:'RIDER-12',created_at:at(12),original_eta:at(-24),latest_eta:at(-24),status:'Preparing',is_late:false,minutes_overdue:0,source:'Synthetic public demo'},
    {order_id:'DEMO-1047',restaurant:'Cedar Bowl Co.',partner:'RIDER-08',created_at:at(24),original_eta:at(5),latest_eta:at(5),status:'Delivered',is_late:true,minutes_overdue:7,source:'Synthetic public demo'},
    {order_id:'DEMO-1046',restaurant:'Ember & Grain',partner:'RIDER-03',created_at:at(38),original_eta:at(4),latest_eta:at(4),status:'Delivered',is_late:false,minutes_overdue:0,source:'Synthetic public demo'},
    {order_id:'DEMO-1045',restaurant:'Little Fig Kitchen',partner:'RIDER-12',created_at:at(51),original_eta:at(17),latest_eta:at(17),status:'Picked Up',is_late:false,minutes_overdue:0,source:'Synthetic public demo'},
    {order_id:'DEMO-1044',restaurant:'Cedar Bowl Co.',partner:null,created_at:at(68),original_eta:at(34),latest_eta:at(34),status:'Cancelled',is_late:false,minutes_overdue:0,source:'Synthetic public demo'},
    {order_id:'DEMO-1043',restaurant:'Northstar Noodles',partner:'RIDER-21',created_at:at(83),original_eta:at(48),latest_eta:at(48),status:'Delivered',is_late:false,minutes_overdue:0,source:'Synthetic public demo'},
    {order_id:'DEMO-1042',restaurant:'Little Fig Kitchen',partner:'RIDER-03',created_at:at(97),original_eta:at(67),latest_eta:at(67),status:'Ready for Pickup',is_late:false,minutes_overdue:0,source:'Synthetic public demo'},
    {order_id:'DEMO-1041',restaurant:'Northstar Noodles',partner:'RIDER-08',created_at:at(121),original_eta:at(86),latest_eta:at(86),status:'Delivered',is_late:false,minutes_overdue:0,source:'Synthetic public demo'}
  ];
  const restaurants=[...new Set(rows.map(x=>x.restaurant))],partners=[...new Set(rows.map(x=>x.partner).filter((x):x is string=>!!x))];
  const summary=()=>{const statuses=rows.reduce<Record<string,number>>((a,x)=>(a[x.status]=(a[x.status]??0)+1,a),{});return {total_orders:rows.length,active_orders:rows.filter(x=>!['Delivered','Cancelled'].includes(x.status)).length,delivered_orders:statuses.Delivered??0,cancelled_orders:statuses.Cancelled??0,late_orders:rows.filter(x=>x.is_late).length,average_delivery_minutes:34.6,statuses,reference_time:new Date().toISOString(),reference_time_label:'Synthetic demo reference',mode:'Synthetic public demo'};};
  const restaurantStats=restaurants.map(name=>({restaurant:name,orders:rows.filter(x=>x.restaurant===name).length}));
  const partnerStats=partners.map(code=>({code,orders:rows.filter(x=>x.partner===code).length}));
  let result:any;
  if(route==='/settings') result={refresh_seconds:15,late_evaluation_seconds:15,mode:'Synthetic static demo',database:'Not connected on GitHub Pages'};
  else if(route==='/dashboard/summary') result=summary();
  else if(route==='/dashboard/order-trends') result=Array.from({length:7},(_,i)=>({label:new Date(now-(6-i)*86_400_000).toLocaleDateString('en-IN',{month:'short',day:'2-digit'}),orders:[21,28,19,32,24,30,rows.length][i]}));
  else if(route==='/dashboard/delivery-performance') result=[{status:'On time',count:5},{status:'Late',count:1},{status:'Cancelled',count:1},{status:'Active',count:1}];
  else if(route==='/analytics/restaurant-performance') result=restaurantStats;
  else if(route==='/analytics/peak-hours') result={interval_minutes:15,buckets:[{time:'12:00',orders:18},{time:'12:15',orders:26},{time:'12:30',orders:22},{time:'19:00',orders:31},{time:'19:15',orders:28},{time:'19:30',orders:24}]};
  else if(route==='/restaurants') result=restaurants.map(name=>({name}));
  else if(route==='/delivery-partners') result=query?partnerStats:partners.map(code=>({code}));
  else if(route==='/orders/late') result=rows.filter(x=>x.is_late);
  else if(route==='/orders') {let filtered=[...rows];const search=params.get('search')?.toLowerCase();if(search)filtered=filtered.filter(x=>x.order_id.toLowerCase().includes(search));for(const [key,getter] of [['status',(x:Order)=>x.status],['restaurant',(x:Order)=>x.restaurant],['partner',(x:Order)=>x.partner]] as const){const v=params.get(key);if(v)filtered=filtered.filter(x=>getter(x)===v)}const page=Number(params.get('page')??1),size=Number(params.get('page_size')??30);result={items:filtered.slice((page-1)*size,page*size),total:filtered.length,page,page_size:size};}
  else if(route.startsWith('/orders/')) {const rest=route.slice('/orders/'.length),[id,tail]=rest.split('/');const order=rows.find(x=>x.order_id===decodeURIComponent(id));if(tail==='timeline')result=[['Order placed',order?.created_at],['Restaurant accepted',order?.created_at],['Preparation started',order?.created_at],['Ready for pickup',null],['Picked up',null],['Delivered',order?.status==='Delivered'?at(2):null]].map(([event,timestamp])=>({event,timestamp,available:!!timestamp,source:'Synthetic demo event'}));else result=order??{};}
  else result=[];
  return result as T;
}
export type Summary={total_orders:number;active_orders:number;delivered_orders:number;cancelled_orders:number;late_orders:number;average_delivery_minutes:number;statuses:Record<string,number>;reference_time:string|null;reference_time_label:string;mode:string};
export type Order={order_id:string;restaurant:string;partner:string|null;created_at:string;original_eta:string;latest_eta:string;status:string;is_late:boolean;minutes_overdue:number;source:string};
export type Page={items:Order[];total:number};
export function reportMetric(name:string,value:number){void fetch(`${API}/instrumentation/client-metric`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,value})}).catch(()=>{});}
