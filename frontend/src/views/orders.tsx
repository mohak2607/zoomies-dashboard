import {useState} from 'react';
import {useQuery} from '@tanstack/react-query';
import {Download,SlidersHorizontal,RotateCcw} from 'lucide-react';
import {get,Page,Order} from '../api';
import {OrderTable,OrderDrawer} from '../widgets';

type FilterItem={name?:string;code?:string};
type SortKey='created_at'|'latest_eta'|'status'|'restaurant';

export default function Orders({late=false}:{late?:boolean}){
  const [search,setSearch]=useState(''),[status,setStatus]=useState(''),[restaurant,setRestaurant]=useState(''),[partner,setPartner]=useState(''),[overdueRange,setOverdueRange]=useState('all');
  const [createdFrom,setCreatedFrom]=useState(''),[createdTo,setCreatedTo]=useState(''),[reference,setReference]=useState('');
  const [sortBy,setSortBy]=useState<SortKey>('created_at'),[sortDir,setSortDir]=useState<'asc'|'desc'>('desc');
  const [page,setPage]=useState(1),[selected,setSelected]=useState<string|null>(null);
  const restaurants=useQuery({queryKey:['restaurants'],queryFn:()=>get<FilterItem[]>('/restaurants')});
  const partners=useQuery({queryKey:['partners'],queryFn:()=>get<FilterItem[]>('/delivery-partners')});
  const runtime=useQuery({queryKey:['runtime-settings'],queryFn:()=>get<{late_evaluation_seconds:number}>('/settings'),enabled:late});
  const params=new URLSearchParams({page:String(page),page_size:'30',sort_by:sortBy,sort_dir:sortDir});
  if(search)params.set('search',search);if(status)params.set('status',status);if(restaurant)params.set('restaurant',restaurant);if(partner)params.set('partner',partner);
  if(createdFrom)params.set('created_from',createdFrom);if(createdTo)params.set('created_to',createdTo);
  if(reference)params.set('reference_time',new Date(reference).toISOString());
  const query=late?`/orders/late${reference?`?reference_time=${encodeURIComponent(new Date(reference).toISOString())}`:''}`:`/orders?${params.toString()}`;
  const q=useQuery({queryKey:['orders',late,search,status,restaurant,partner,createdFrom,createdTo,reference,sortBy,sortDir,page],queryFn:()=>get<Page|Order[]>(query),refetchInterval:late?(runtime.data?.late_evaluation_seconds??15)*1000:false});
  const allItems=Array.isArray(q.data)?q.data:(q.data?.items??[]);
  const filteredItems=late?allItems.filter(x=>overdueRange==='lt5'?x.minutes_overdue<5:overdueRange==='5to15'?x.minutes_overdue>=5&&x.minutes_overdue<=15:overdueRange==='gt15'?x.minutes_overdue>15:true):allItems;
  const items=late?filteredItems.slice((page-1)*30,page*30):filteredItems;
  const total=late?filteredItems.length:(Array.isArray(q.data)?items.length:q.data?.total??0);
  const toggleSort=(key:SortKey)=>{setSortDir(sortBy===key&&sortDir==='asc'?'desc':'asc');setSortBy(key);setPage(1)};
  const clearFilters=()=>{setSearch('');setStatus('');setRestaurant('');setPartner('');setCreatedFrom('');setCreatedTo('');setReference('');setOverdueRange('all');setPage(1)};
  const exportRows=()=>{const cell=(x:unknown)=>`"${String(x??'').replace(/"/g,'""')}"`;const csv=[['Order ID','Restaurant','Created','Status','Latest ETA','Partner'].map(cell).join(','),...items.map(x=>[x.order_id,x.restaurant,x.created_at,x.status,x.latest_eta,x.partner].map(cell).join(','))].join('\r\n');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='zoomies-orders.csv';a.click();URL.revokeObjectURL(a.href)};
  return <div className="content">
    <div className="page-head"><div><div className="eyebrow">ORDER MANAGEMENT</div><h1>{late?'Late orders':'All orders'}</h1><p>{late?'Historical late deliveries use actual delivery times. Set a reference time to evaluate active historical orders.':'Search, filter, sort and inspect order lifecycle details from the imported dataset.'}</p></div><div className="head-actions">{late&&<label className="date-button"><span>Reference time</span><input aria-label="Historical reference time" type="datetime-local" value={reference} onChange={e=>setReference(e.target.value)} style={{width:128,border:0,color:'#6d7888',font:'10px DM Sans'}}/></label>}<button className="secondary-button" onClick={exportRows}><Download size={13}/> Export</button></div></div>
    <div className="notice"><SlidersHorizontal size={14}/><div><b>{late?'Late delivery view':'Historical CSV records'}</b><span> · {late?'Delivered lateness compares actual delivery to latest approved ETA; active lateness uses the selected reference.':'No historical status changes are inferred from the CSV.'}</span></div></div>
    <div className="panel table-panel"><div className="table-toolbar"><h2>{late?'Late deliveries':'Orders'} <span style={{fontWeight:400,color:'#9aa3b0'}}>({total.toLocaleString()})</span></h2><div className="filters">{late?<select className="select" value={overdueRange} onChange={e=>{setOverdueRange(e.target.value);setPage(1)}}><option value="all">All late orders</option><option value="lt5">Under 5 min</option><option value="5to15">5–15 min</option><option value="gt15">Over 15 min</option></select>:<><input className="search" placeholder="Search order ID" value={search} onChange={e=>{setSearch(e.target.value);setPage(1)}}/><select className="select" value={status} onChange={e=>{setStatus(e.target.value);setPage(1)}}><option value="">All statuses</option>{['Delivered','Picked Up','Preparing','Ready for Pickup','Cancelled'].map(x=><option key={x}>{x}</option>)}</select><select className="select" value={restaurant} onChange={e=>{setRestaurant(e.target.value);setPage(1)}}><option value="">All restaurants</option>{restaurants.data?.map(x=><option key={x.name} value={x.name}>{x.name}</option>)}</select><select className="select" value={partner} onChange={e=>{setPartner(e.target.value);setPage(1)}}><option value="">All partners</option>{partners.data?.map(x=><option key={x.code} value={x.code}>{x.code}</option>)}</select><label className="select">From <input aria-label="Created from" type="date" value={createdFrom} onChange={e=>{setCreatedFrom(e.target.value);setPage(1)}} style={{border:0,width:92,font:'9px DM Sans'}}/></label><label className="select">To <input aria-label="Created to" type="date" value={createdTo} onChange={e=>{setCreatedTo(e.target.value);setPage(1)}} style={{border:0,width:92,font:'9px DM Sans'}}/></label></>}<button className="secondary-button clear-filters" onClick={clearFilters}><RotateCcw size={13}/> Clear filters</button></div></div>
    {q.isLoading?<div className="loading">Loading order records…</div>:q.isError?<div className="error">Unable to load order records.</div>:items.length?<OrderTable items={items} onSelect={setSelected} onSort={late?undefined:toggleSort} sortBy={sortBy} sortDir={sortDir}/>:<div className="empty">No matching orders in this historical dataset.</div>}
    <div className="table-footer"><span>Showing {items.length?((page-1)*30+1):0}–{Math.min(page*30,total)} of {total.toLocaleString()}</span><div className="pager"><button disabled={page<=1} onClick={()=>setPage(page-1)}>Previous</button><button disabled={page*30>=total} onClick={()=>setPage(page+1)}>Next</button></div></div></div>{selected&&<OrderDrawer id={selected} close={()=>setSelected(null)}/>}</div>
}
