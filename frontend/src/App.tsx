import { useEffect, useMemo, useState } from "react";
import { api, publicPreview, change, errorText, money, number, pct, tone, type Company, type Portfolio, type Quote, type ScreenRow, type Security, type Status } from "./api";
import { Button, Chart, Empty, MetricCard, Notice, Panel, QuoteBadge, QuoteChange, SecurityMark, Tag, useAction, useLoad } from "./components";
import { Icon, Mark } from "./icons";
import { ResearchViews } from "./views";
import "./style.css";

const groups = [
  {label:"WORKSPACE", items:[["overview","Overview","grid"],["explorer","Market explorer","pulse"],["screener","Stock screener","filter"],["company","Company research","search"],["portfolio","Portfolio","brief"]]},
  {label:"RESEARCH LAB", items:[["news","Market news","news"],["technical","Technical analysis","chart"],["fundamental","Fundamentals","layers"],["valuation","Valuation","value"],["forecast","Forecasts","forecast"],["backtest","Backtesting","flask"],["wealth","Wealth simulator","target"]]},
  {label:"SYSTEM",items:[["alerts","Alerts","bell"],["assistant","Local AI","spark"],["settings","Settings","settings"]]}
];
const previewPages = new Set(["overview","explorer","screener","company","technical","fundamental","settings"]);
const visibleGroups=publicPreview ? groups.map(g=>({...g,items:g.items.filter(i=>previewPages.has(i[0]))})).filter(g=>g.items.length) : groups;
const allPages=visibleGroups.flatMap(g=>g.items);
const validPage=()=>allPages.some(i=>i[0]===location.hash.slice(1)) ? location.hash.slice(1) : "overview";
const stamp=(s?:string|null)=>s ? s.length===10 ? s : new Date(s).toLocaleString() : "No timestamp";

export default function App() {
  const [page,setPage]=useState(validPage);
  const [selected,setSelected]=useState("AAPL");
  const [watch,setWatch]=useState<Quote[]>([]);
  const [connection,setConnection]=useState("connecting");
  const [modal,setModal]=useState<"watch"|"search"|null>(null);
  const [menu,setMenu]=useState(false);
  const status=useLoad<Status>("/status");
  const universe=useLoad<Security[]>("/symbols");
  const company=useLoad<Company>(`/company/${encodeURIComponent(selected)}`);
  const screen=useLoad<ScreenRow[]>("/screener");
  const portfolio=useLoad<Portfolio>("/portfolio");
  const [socketError,setSocketError]=useState("");
  useEffect(()=>{
    const fn=()=>{setPage(validPage());setMenu(false);};
    addEventListener("hashchange",fn); return ()=>removeEventListener("hashchange",fn);
  },[]);
  useEffect(()=>{
    if(publicPreview) {
      let active=true;
      api<Quote[]>("/watchlist").then(q=>{if(active){setWatch(q);setConnection("demo");}}).catch(e=>{if(active)setSocketError(errorText(e));});
      return ()=>{active=false;};
    }
    let ws:WebSocket|null=null, timer:ReturnType<typeof setTimeout>|undefined, stopped=false, delay=1000;
    function connect() {
      if(stopped)return;
      ws=new WebSocket(`${location.protocol==="https:"?"wss":"ws"}://${location.host}/api/v1/quotes`);
      ws.onopen=()=>{delay=1000;setSocketError("");};
      ws.onmessage=e=>{try {const d=JSON.parse(e.data);setWatch(d.quotes);setConnection(d.connection);}catch {setSocketError("Invalid stream message");}};
      ws.onclose=()=>{if(!stopped){setConnection("disconnected");timer=setTimeout(connect,delay);delay=Math.min(delay*2,30000);}};
      ws.onerror=()=>ws?.close();
    }
    connect();
    return ()=>{stopped=true;if(timer)clearTimeout(timer);ws?.close();};
  },[]);
  function go(p:string){const target=allPages.some(i=>i[0]===p)?p:"company";setPage(target);location.hash=target;setMenu(false);}
  function openCompany(s:string,p="company"){setSelected(s.toUpperCase());setModal(null);go(p);}
  function refresh(){status.reload();universe.reload();company.reload();screen.reload();portfolio.reload();}
  const activeCompany=company.data ? {...company.data, quote:watch.find(q=>q.symbol===company.data?.symbol)||company.data.quote} : null;
  const current=allPages.find(i=>i[0]===page)?.[1]||"Overview";
  const nameMap=useMemo(()=>new Map((universe.data||[]).map(s=>[s.symbol,s])),[universe.data]);
  return <div className="app-shell">
    {!publicPreview&&<AlertMonitor/>}
    <aside className={`sidebar ${menu?"open":""}`}>
      <div className="brand"><div className="brand-mark"><Mark/></div><div><strong>Iftikhar Vector</strong><small>RESEARCH TERMINAL</small></div></div>
      <nav aria-label="Main navigation">{visibleGroups.map(g=><div className="nav-group" key={g.label}><div className="nav-label">{g.label}</div>
        {g.items.map(([id,label,icon])=><button key={id} className={`nav-item ${page===id?"active":""}`} onClick={()=>go(id)}><Icon name={icon}/><span>{label}</span>{page===id&&<i/>}</button>)}
      </div>)}{!publicPreview&&<div className="nav-group"><div className="nav-label">SIMULATION</div><button className="nav-item" onClick={()=>window.open("http://127.0.0.1:8000/quanth/","_blank","noopener,noreferrer")}><Icon name="pulse"/><span>QUANTH paper lab ↗</span></button></div>}</nav>
      <div className="sidebar-bottom"><span className="avatar">IV</span><div><strong>{publicPreview?"Public preview":"Local workspace"}</strong><small>{publicPreview?"Synthetic data":"Private by default"}</small></div><Icon name="shield" size={17}/></div>
    </aside>
    {menu&&<button className="scrim" aria-label="Close navigation" onClick={()=>setMenu(false)}/>}
    <div className="workspace">
      <header className="topbar"><div className="crumb"><button className="mobile-menu" onClick={()=>setMenu(!menu)} aria-label="Open navigation"><Icon name="menu"/></button><span>Workspace</span><Icon name="chevron" size={14}/><strong>{current}</strong></div>
        <div className="top-actions"><button className="search-trigger" onClick={()=>setModal("search")}><Icon name="search" size={17}/><span>Find a company</span></button>
          <span className={`connection-pill ${connection==="connected"?"connected":""}`}><i/>{publicPreview?"Demo only":status.data?.mode==="demo"?"Demo workspace":connection==="connected"?"Feed connected":connection}</span></div>
      </header>
      <main className="content">
        {status.error&&<Notice kind="error">Backend unavailable. Start the local FastAPI service on port 8000. {status.error}</Notice>}
        {status.data?.mode==="live"&&!status.data.market_configured&&<Notice kind="error">Configure the selected market provider in backend/.env and restart the backend.</Notice>}
        {status.data?.selection_error&&<Notice kind="error">Saved watchlist and alerts exceed the provider limit. Edit the watchlist or remove alerts to resume streaming.</Notice>}
        {socketError&&<Notice kind="error">{socketError}</Notice>}
        {status.data?.mode==="demo"&&<div className="demo-banner"><Icon name="shield" size={16}/><span>{publicPreview?"Public preview · All prices and financials are synthetic. Live data requires the local terminal.":"Demo workspace · Prices and financials are simulated. Configure a data provider in Settings for live research."}</span><button onClick={()=>go("settings")}>Settings <Icon name="chevron" size={13}/></button></div>}
        {!publicPreview&&page==="overview"&&status.data?.mode==="demo"&&<section className="launch-card">
          <div className="launch-icon"><Icon name="pulse" size={23}/></div>
          <div><div className="eyebrow">MARKET CONNECTION</div><h2>Connect your live feed</h2>
            <p>Set up Alpaca IEX locally to stream your watchlist and verify real market data.</p></div>
          <Button onClick={()=>go("settings")}>Set up live data <Icon name="chevron" size={15}/></Button>
        </section>}
        {publicPreview&&page==="settings"&&<section className="panel"><div className="panel-head"><div><h2>Live market connection</h2><p>Available in the private local terminal</p></div></div>
          <p className="muted">This public preview uses synthetic data. Run the local application to connect your Alpaca account. Never enter API keys on a public website.</p>
          <p><a href="https://github.com/hassaniftikhar1/iftikhar-vector#run-locally">Open local setup instructions</a></p></section>}
        {page==="overview"&&<Overview watch={watch} names={nameMap} company={activeCompany} screen={screen.data} portfolio={portfolio.data} selected={selected}
          select={setSelected} open={openCompany} edit={()=>setModal("watch")} go={go} status={status.data} refresh={refresh}/>}
        {page==="explorer"&&<Explorer universe={universe.data||[]} watch={watch} open={openCompany} edit={()=>setModal("watch")}/>}
        {page==="screener"&&<Screener rows={screen.data} error={screen.error} open={openCompany} reload={screen.reload}/>}
        {!(publicPreview&&page==="settings")&&!["overview","explorer","screener"].includes(page)&&<ResearchViews key={page} page={page} selected={selected} select={setSelected}
          universe={universe.data||[]} company={activeCompany} companyError={company.error} status={status.data} portfolio={portfolio.data} refresh={refresh} open={openCompany}/>}
      </main>
    </div>
    {modal&&<SearchModal mode={modal} limit={status.data?.watchlist_limit||50} universe={universe.data||[]} watch={watch} close={()=>setModal(null)}
      open={openCompany} saved={q=>{setWatch(q);refresh();setModal(null);}}/>}
  </div>;
}

function AlertMonitor() {
  useEffect(()=>{
    let stopped=false, initialized=false;
    const seen=new Set<string>();
    async function check() {
      if(localStorage.getItem("iv-notifications")!=="on" || !("Notification" in window) || Notification.permission!=="granted") {
        initialized=false; seen.clear(); return;
      }
      try {
        const alerts=await api<import("./api").Alert[]>("/alerts");
        if(stopped)return;
        for(const alert of alerts) {
          const key=alert.id+":"+alert.triggered_at;
          if(alert.triggered && !seen.has(key)) {
            seen.add(key);
            if(initialized) new Notification(alert.symbol+" price alert",{body:alert.direction+" "+money(alert.threshold)});
          }
        }
        initialized=true;
      } catch { /* Retry on the next interval. */ }
    }
    void check();
    const timer=setInterval(()=>void check(),10000);
    return ()=>{stopped=true;clearInterval(timer);};
  },[]);
  return null;
}

function Overview({watch,names,company,screen,portfolio,selected,select,open,edit,go,status,refresh}:{
  watch:Quote[];names:Map<string,Security>;company:Company|null;screen:ScreenRow[]|null;portfolio:Portfolio|null;
  selected:string;select:(s:string)=>void;open:(s:string,p?:string)=>void;edit:()=>void;go:(p:string)=>void;status:Status|null;refresh:()=>void;
}) {
  const [range,setRange]=useState("1Y");
  const historyAction=useAction();
  const bars=company?.symbol===selected ? company.history : [];
  const n=({"1M":22,"3M":66,"6M":126,"1Y":252,"ALL":99999} as Record<string,number>)[range];
  const shown=bars.slice(-n);
  const leaders=(screen||[]).filter(r=>r.score!=null).slice(0,5);
  return <>
    <div className="page-title"><div><div className="eyebrow"><span className="eyeline"/> INVESTMENT WORKSPACE</div><h1>Market overview</h1><p>Explore markets, research signals and portfolio exposure.</p></div>
      <Button variant="secondary" onClick={edit}><Icon name="plus" size={16}/> Edit watchlist</Button></div>
    <div className="metrics-grid">
      <MetricCard label="Watchlist" value={watch.length} detail="Selected securities" icon="pulse"/>
      <MetricCard label="Research coverage" value={`${(screen||[]).filter(r=>r.score!=null).length} / ${screen?.length||0}`} detail="Complete factor scores" icon="layers"/>
      <MetricCard label="Portfolio value" value={money(portfolio?.total,0)} detail="Cash and marked positions" icon="brief"/>
      <MetricCard label="Portfolio profit" value={money(portfolio?.profit,0)} detail="After recorded cash flows" icon="chart"/>
    </div>
    <div className="overview-grid">
      <Panel title="Price history" subtitle="Selected security · daily closes" action={<select aria-label="Chart security" className="compact" value={selected} onChange={e=>select(e.target.value)}>
        {[...new Set([selected,...watch.map(w=>w.symbol)])].map(s=><option key={s}>{s}</option>)}</select>} className="chart-panel">
        <div className="chart-heading"><div><div className="chart-price">{money(company?.quote.price)} <span className={tone(company?change(company.quote):null)}>{company&&change(company.quote)!=null ? `${change(company.quote)!>=0?"+":""}${pct(change(company.quote),2)}`:""}</span></div>
          <div className="muted">{company?.name||selected} {company&&<QuoteBadge q={company.quote}/>}</div></div>
          <div className="range-tabs">{["1M","3M","6M","1Y","ALL"].map(r=><button className={r===range?"selected":""} key={r} onClick={()=>setRange(r)}>{r}</button>)}</div></div>
        <Chart values={shown.map(b=>b.close)} labels={shown.map(b=>b.day)}/>
        {!shown.length&&status?.mode==="live"&&status.market_provider==="Alpaca IEX"&&status.market_configured&&
          <div className="toolbar"><Button variant="secondary" disabled={historyAction.busy} onClick={()=>historyAction.run(()=>api(`/history/${encodeURIComponent(selected)}/alpaca`,"POST"),()=>refresh())}>Load IEX history</Button></div>}
        {historyAction.error&&<Notice kind="error">{historyAction.error}</Notice>}
        <div className="panel-foot"><span>Source · {shown.at(-1)?.source||"Unavailable"} · {shown.at(-1)?.day||"No date"} · USD</span><button onClick={()=>open(selected)}>Research company <Icon name="chevron" size={14}/></button></div>
      </Panel>
      <Panel title="Watchlist" subtitle="Selected securities" action={<Button variant="ghost" onClick={edit}><Icon name="plus" size={16}/> Edit</Button>}>
        <div className="watch-list">{watch.length===0&&<Empty>No securities selected.</Empty>}{watch.map(q=><button className="watch-row" key={q.symbol} onClick={()=>select(q.symbol)}>
          <SecurityMark symbol={q.symbol}/><span className="watch-name"><strong>{q.symbol}</strong><small>{names.get(q.symbol)?.name||q.symbol}</small></span>
          <span className="watch-price"><strong>{money(q.price)}</strong><small><QuoteChange q={q}/></small>
            <small title={stamp(q.event_time)}>{q.mode} · {q.currency||"USD"} · {q.source||"No source"}</small>
            <small>{stamp(q.event_time)}</small></span></button>)}</div>
        <div className="panel-foot"><span>{watch.length} selected</span><button onClick={()=>go("explorer")}>Explore market <Icon name="chevron" size={14}/></button></div>
      </Panel>
    </div>
    <Panel title="Research leaders" subtitle="Transparent factor scores across covered securities" action={<Button variant="secondary" onClick={()=>go("screener")}>Open screener <Icon name="chevron" size={14}/></Button>}>
      <div className="table-scroll"><table><thead><tr><th>Company</th><th>Sector</th><th>Price</th><th>12M momentum</th><th>Score</th></tr></thead>
        <tbody>{leaders.map(r=><tr key={r.symbol} onClick={()=>open(r.symbol)}><td><button className="cell-name" onClick={()=>open(r.symbol)}><SecurityMark symbol={r.symbol}/><span><strong>{r.symbol}</strong><small>{r.name}</small></span></button></td>
          <td>{r.sector}</td><td>{money(r.quote.price)}</td><td className={tone(r.metrics.momentum)}>{pct(r.metrics.momentum)}</td><td><span className="score-pill">{number(r.score,1)}</span></td></tr>)}</tbody></table>
        {!leaders.length&&<Empty>Scores appear when sufficient source data is available.</Empty>}</div>
    </Panel>
  </>;
}

function Explorer({universe,watch,open,edit}:{universe:Security[];watch:Quote[];open:(s:string)=>void;edit:()=>void}) {
  const [query,setQuery]=useState("");
  const rows=universe.filter(s=>`${s.symbol} ${s.name} ${s.sector}`.toLowerCase().includes(query.toLowerCase()));
  const wm=new Map(watch.map(q=>[q.symbol,q]));
  return <><div className="page-title"><div><div className="eyebrow"><span className="eyeline"/> MARKET UNIVERSE</div><h1>Market explorer</h1><p>Search your imported universe and open company research.</p></div><Button onClick={edit}><Icon name="plus" size={16}/> Manage watchlist</Button></div>
    {universe.some(s=>s.source==="Illustrative sample universe")&&<Notice kind="demo">This is a small illustrative universe. Import a permitted, dated constituent list in Settings for broader coverage.</Notice>}
    <Panel title="Securities" subtitle={`${rows.length} matching records`} action={<input className="search-input" placeholder="Search symbol or company" value={query} onChange={e=>setQuery(e.target.value)}/>}>
      <div className="table-scroll"><table><thead><tr><th>Company</th><th>Sector</th><th>Price</th><th>Data status</th></tr></thead><tbody>
        {rows.map(s=><tr key={s.symbol}><td><button className="cell-name" onClick={()=>open(s.symbol)}><SecurityMark symbol={s.symbol}/><span><strong>{s.symbol}</strong><small>{s.name}</small></span></button></td><td>{s.sector}</td><td>{money(wm.get(s.symbol)?.price)}</td><td>{wm.has(s.symbol)?<QuoteBadge q={wm.get(s.symbol)!}/>:<Tag>Not watched</Tag>}</td></tr>)}
      </tbody></table>{!rows.length&&<Empty>No matching securities.</Empty>}</div></Panel></>;
}

function Screener({rows,error,open,reload}:{rows:ScreenRow[]|null;error:string;open:(s:string)=>void;reload:()=>void}) {
  const [sector,setSector]=useState("All sectors"),[query,setQuery]=useState(""),[sort,setSort]=useState("score");
  const sectors=[...new Set((rows||[]).map(r=>r.sector))].sort();
  const result=(rows||[]).filter(r=>(sector==="All sectors"||r.sector===sector)&&`${r.symbol} ${r.name}`.toLowerCase().includes(query.toLowerCase()))
    .sort((a,b)=>{const av=sort==="score"?a.score:sort==="momentum"?a.metrics.momentum:sort==="yield"?a.financial.fcf_yield:a.financial.growth;
      const bv=sort==="score"?b.score:sort==="momentum"?b.metrics.momentum:sort==="yield"?b.financial.fcf_yield:b.financial.growth;return (bv??-Infinity)-(av??-Infinity);});
  return <><div className="page-title"><div><div className="eyebrow"><span className="eyeline"/> FACTOR RESEARCH</div><h1>Stock screener</h1><p>Compare quality, value, growth, momentum and risk using available data.</p></div><Button variant="secondary" onClick={reload}><Icon name="refresh" size={16}/> Refresh</Button></div>
    <Notice>Scores use sector percentiles when at least three peers are present, otherwise the available universe. A complete score requires all five factors.</Notice>
    {error&&<Notice kind="error">{error}</Notice>}
    <Panel title="Factor ranking" subtitle="Research aid · not an investment recommendation">
      <div className="toolbar"><input placeholder="Search securities" value={query} onChange={e=>setQuery(e.target.value)}/><select value={sector} onChange={e=>setSector(e.target.value)}>{["All sectors",...sectors].map(s=><option key={s}>{s}</option>)}</select>
        <select value={sort} onChange={e=>setSort(e.target.value)}><option value="score">Total score</option><option value="momentum">Momentum</option><option value="yield">FCF yield</option><option value="growth">Growth</option></select></div>
      <div className="table-scroll"><table><thead><tr><th>Company</th><th>Sector</th><th>ROE</th><th>FCF yield</th><th>Growth</th><th>Momentum</th><th>Score / 100</th></tr></thead><tbody>
        {result.map(r=><tr key={r.symbol}><td><button className="cell-name" onClick={()=>open(r.symbol)}><SecurityMark symbol={r.symbol}/><span><strong>{r.symbol}</strong><small>{r.name}</small></span></button></td>
          <td>{r.sector}</td><td>{pct(r.financial.roe)}</td><td>{pct(r.financial.fcf_yield)}</td><td>{pct(r.financial.growth)}</td><td>{pct(r.metrics.momentum)}</td><td>{r.score==null?<Tag>{pct(r.coverage,0)} coverage</Tag>:<span className="score-pill">{number(r.score,1)}</span>}</td></tr>)}
      </tbody></table>{!result.length&&<Empty>No matching results.</Empty>}</div>
    </Panel></>;
}

function SearchModal({mode,limit,universe,watch,close,open,saved}:{mode:"watch"|"search";limit:number;universe:Security[];watch:Quote[];close:()=>void;open:(s:string)=>void;saved:(q:Quote[])=>void}) {
  const [query,setQuery]=useState("");
  const [selected,setSelected]=useState(watch.map(q=>q.symbol));
  const action=useAction();
  const rows=universe.filter(s=>`${s.symbol} ${s.name} ${s.sector}`.toLowerCase().includes(query.toLowerCase())).slice(0,100);
  useEffect(()=>{const f=(e:KeyboardEvent)=>{if(e.key==="Escape")close();};addEventListener("keydown",f);return()=>removeEventListener("keydown",f);},[close]);
  function toggle(s:string){setSelected(v=>v.includes(s)?v.filter(x=>x!==s):v.length<limit?[...v,s]:v);}
  return <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)close();}}><section className="modal" role="dialog" aria-modal="true" aria-label={mode==="watch"?"Manage watchlist":"Find company"}>
    <div className="panel-head"><div><h2>{mode==="watch"?"Manage watchlist":"Find a company"}</h2><p>{mode==="watch"?`${selected.length} of ${limit} selected · alerts share this limit`:"Search the current universe"}</p></div><Button variant="ghost" onClick={close}><Icon name="close"/></Button></div>
    <input autoFocus className="modal-search" placeholder="Search ticker or company…" value={query} onChange={e=>setQuery(e.target.value)}/>
    <div className="modal-list">{rows.map(s=><button key={s.symbol} className="search-result" onClick={()=>mode==="watch"?toggle(s.symbol):open(s.symbol)}>
      <SecurityMark symbol={s.symbol}/><span><strong>{s.symbol}</strong><small>{s.name} · {s.sector}</small></span>
      {mode==="watch"?<span className="check-box">{selected.includes(s.symbol)?"✓":"+"}</span>:<Icon name="chevron" size={16}/>}</button>)}
      {!rows.length&&<Empty>No matching securities.</Empty>}</div>
    {action.error&&<Notice kind="error">{action.error}</Notice>}
    {mode==="watch"&&<div className="modal-footer"><Button variant="secondary" onClick={close}>Cancel</Button><Button disabled={action.busy} onClick={()=>action.run(()=>api<Quote[]>("/watchlist","PUT",{symbols:selected}),saved)}>Save watchlist</Button></div>}
  </section></div>;
}
