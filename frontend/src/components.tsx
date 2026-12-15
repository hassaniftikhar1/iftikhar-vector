import { useCallback, useEffect, useState, type ReactNode } from "react";
import { api, errorText, money, pct, change, tone, type Quote } from "./api";
import { Icon } from "./icons";

export function useLoad<T>(path: string | null) {
  const [data,setData] = useState<T | null>(null);
  const [error,setError] = useState("");
  const [version,setVersion] = useState(0);
  const [loading,setLoading] = useState(false);
  const reload = useCallback(() => setVersion(v=>v+1), []);
  useEffect(()=>{
    let active=true;
    setData(null); setError("");
    if (!path) { setLoading(false); return; }
    setLoading(true);
    api<T>(path).then(d=>{if(active)setData(d);}).catch(e=>{if(active)setError(errorText(e));}).finally(()=>{if(active)setLoading(false);});
    return ()=>{active=false;};
  },[path,version]);
  return {data,error,loading,reload,setData};
}
export function useAction() {
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  async function run<T>(fn:()=>Promise<T>, done?: (result:T)=>void) {
    setError(""); setBusy(true);
    try { const result=await fn(); done?.(result); return result; }
    catch(e){setError(errorText(e));}
    finally{setBusy(false);}
  }
  return {error,busy,run,setError};
}
export function Panel({title,subtitle,action,children,className=""}: {title?:string;subtitle?:string;action?:ReactNode;children:ReactNode;className?:string}) {
  return <section className={`panel ${className}`}>
    {title && <div className="panel-head"><div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>{action}</div>}
    {children}
  </section>;
}
export function Notice({children, kind="info"}:{children:ReactNode;kind?:"info"|"error"|"demo"}) {
  return <div className={`notice ${kind}`}>{children}</div>;
}
export function Empty({children}:{children:ReactNode}) { return <div className="empty">{children}</div>; }
export function Tag({children,kind=""}:{children:ReactNode;kind?:string}) { return <span className={`tag ${kind}`}>{children}</span>; }
export function QuoteChange({q}:{q:Quote}) {
  const c=change(q);
  return <span className={tone(c)}>{c == null ? "—" : (c>=0?"+":"")+pct(c,2)}</span>;
}
export function QuoteBadge({q}:{q:Quote}) {
  return <Tag kind={q.mode==="live"?"live":q.mode==="demo"?"demo":""}>{q.mode==="live"?"Live":q.mode==="demo"?"Demo":q.mode==="historical"?"Historical":q.mode==="stale"?"Stale":q.mode==="snapshot"?"Snapshot":"Unavailable"}</Tag>;
}
export function SecurityMark({symbol}:{symbol:string}) {
  const colors=["#315c86","#49549a","#24695f","#78558c","#7c563c","#386578","#6b4b72"];
  const i=[...symbol].reduce((a,c)=>a+c.charCodeAt(0),0)%colors.length;
  return <span className="security-mark" style={{background:colors[i]}}>{symbol.slice(0,2)}</span>;
}
export function MetricCard({label,value,detail,icon}:{label:string;value:ReactNode;detail:ReactNode;icon:string}) {
  return <div className="metric-card"><div className="metric-label"><span>{label}</span><Icon name={icon} size={17}/></div>
    <div className="metric-value">{value}</div><div className="metric-detail">{detail}</div></div>;
}
export function Chart({values,labels=[],currency=true,color="#40d9b8"}:{values:number[];labels?:string[];currency?:boolean;color?:string}) {
  if (values.length<2) return <Empty>Insufficient data for a chart. Import history in Settings.</Empty>;
  const w=760,h=250, l=12,r=76,t=14,b=34;
  const min=Math.min(...values),max=Math.max(...values),pad=(max-min)*.08 || max*.05 || 1;
  const lo=min-pad,hi=max+pad,ww=w-l-r,hh=h-t-b;
  const x=(i:number)=>l+i/(values.length-1)*ww;
  const y=(v:number)=>t+(hi-v)/(hi-lo)*hh;
  const pts=values.map((v,i)=>`${x(i).toFixed(2)},${y(v).toFixed(2)}`);
  const line="M"+pts.join(" L");
  const area=line+` L${x(values.length-1)},${t+hh} L${l},${t+hh} Z`;
  const id="gradient-"+color.replace("#","")+(currency?"c":"n");
  const fmt=(n:number)=>currency?money(n,0):new Intl.NumberFormat("en-US",{maximumFractionDigits:2}).format(n);
  return <div className="chart-wrap"><svg className="chart" viewBox={`0 0 ${w} ${h}`} role="img" aria-label="Time series chart">
    <defs><linearGradient id={id} x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor={color} stopOpacity=".26"/><stop offset="100%" stopColor={color} stopOpacity="0"/></linearGradient></defs>
    {Array.from({length:5},(_,i)=>{const v=hi-(hi-lo)*i/4;const yy=y(v);return <g key={i}><line x1={l} x2={w-r+4} y1={yy} y2={yy} className="chart-grid"/><text x={w-r+12} y={yy+4} className="chart-label">{fmt(v)}</text></g>;})}
    <path d={area} fill={`url(#${id})`}/><path d={line} fill="none" stroke={color} strokeWidth="2.3" strokeLinejoin="round" strokeLinecap="round" vectorEffect="non-scaling-stroke"/>
    <circle cx={x(values.length-1)} cy={y(values[values.length-1])} r="4" fill={color}/>
    {labels.length>0 && Array.from({length:5},(_,i)=>{const ix=Math.round((values.length-1)*i/4);return <text key={i} x={x(ix)} y={h-8} textAnchor={i===0?"start":i===4?"end":"middle"} className="chart-label">{labels[ix]?.slice(0,10)||""}</text>;})}
  </svg></div>;
}
export function Field({label,children,hint}:{label:string;children:ReactNode;hint?:string}) {
  return <label className="field"><span>{label}</span>{children}{hint && <small>{hint}</small>}</label>;
}
export function Button({children,onClick,variant="primary",disabled=false,type="button"}:{children:ReactNode;onClick?:()=>void;variant?:string;disabled?:boolean;type?:"button"|"submit"}) {
  return <button type={type} className={`button ${variant}`} onClick={onClick} disabled={disabled}>{children}</button>;
}
