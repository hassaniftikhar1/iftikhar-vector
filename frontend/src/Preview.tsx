import { useState } from "react";
import { Icon, Mark } from "./icons";
import { Button, Panel, SecurityMark } from "./components";
import { money } from "./api";
import "./style.css";

// Deliberately synthetic fixtures. These values never represent a market feed.
const samples = [
  { symbol:"AAPL", name:"Apple", sector:"Information Technology", price:120, change:1.2 },
  { symbol:"MSFT", name:"Microsoft", sector:"Information Technology", price:240, change:-2.4 },
  { symbol:"NVDA", name:"NVIDIA", sector:"Information Technology", price:80, change:2 },
  { symbol:"AMZN", name:"Amazon", sector:"Consumer Discretionary", price:150, change:.75 },
  { symbol:"GOOGL", name:"Alphabet", sector:"Communication Services", price:100, change:-1 },
  { symbol:"JPM", name:"JPMorgan Chase", sector:"Financials", price:180, change:1.8 },
  { symbol:"V", name:"Visa", sector:"Financials", price:200, change:1 },
  { symbol:"XOM", name:"Exxon Mobil", sector:"Energy", price:90, change:-.9 }
];
const defaults = ["AAPL","MSFT","NVDA","AMZN"];
const storageKey = "iftikhar-vector-preview-watchlist-v1";
function loadWatch(): string[] {
  try {
    const raw: unknown = JSON.parse(localStorage.getItem(storageKey) || "null");
    if (Array.isArray(raw)) return [...new Set(raw.filter((s): s is string => typeof s === "string" && samples.some(v=>v.symbol===s)))];
  } catch { /* Storage can be disabled. */ }
  return defaults;
}
export default function Preview() {
  const [page,setPage] = useState<"overview"|"explorer"|"settings">("overview");
  const [watch,setWatch] = useState(loadWatch);
  const [query,setQuery] = useState("");
  const [selected,setSelected] = useState("AAPL");
  const [storageError,setStorageError] = useState(false);
  function toggle(symbol:string) {
    const next=watch.includes(symbol)?watch.filter(s=>s!==symbol):[...watch,symbol];
    setWatch(next);
    try { localStorage.setItem(storageKey,JSON.stringify(next)); setStorageError(false); }
    catch { setStorageError(true); }
  }
  const company=samples.find(s=>s.symbol===selected)!;
  const rows=page==="explorer"?samples.filter(s=>(s.symbol+" "+s.name+" "+s.sector).toLowerCase().includes(query.toLowerCase())):samples.filter(s=>watch.includes(s.symbol));
  const pages = [["overview","Overview","grid"],["explorer","Market explorer","pulse"],["settings","Settings","settings"]] as const;
  return <div className="app-shell">
    <aside className="sidebar preview-sidebar">
      <div className="brand"><div className="brand-mark"><Mark/></div><div><strong>Iftikhar Vector</strong><small>RESEARCH TERMINAL</small></div></div>
      <nav aria-label="Preview navigation"><div className="nav-label">WORKSPACE</div>
        {pages.map(([id,label,icon])=><button key={id} className={`nav-item ${page===id?"active":""}`} onClick={()=>setPage(id)}><Icon name={icon}/><span>{label}</span></button>)}
      </nav><div className="sidebar-bottom"><span className="avatar">IV</span><div><strong>Public preview</strong><small>Sample workspace</small></div></div>
    </aside>
    <div className="workspace"><header className="topbar"><div className="crumb">Workspace <Icon name="chevron" size={14}/><strong>{pages.find(p=>p[0]===page)?.[1]}</strong></div><span className="connection-pill"><i/> Demo only</span></header>
      <main className="content">
        <div className="demo-banner"><Icon name="shield" size={16}/> Public preview · All prices and changes are synthetic. No live market connection.</div>
        <div className="preview-nav">{pages.map(([id,label])=><Button key={id} variant={page===id?"primary":"ghost"} onClick={()=>setPage(id)}>{label}</Button>)}</div>
        {page==="settings"?<><div className="page-title"><div><div className="eyebrow">WORKSPACE SETTINGS</div><h1>Settings</h1></div></div>
          <Panel title="Connect live market data" subtitle="Available in the local terminal">
            <p className="muted">This public preview cannot securely store API keys or run the private backend. For live Alpaca data, run the local application using the repository instructions. Enter keys only in its local Settings page.</p>
            <p><a href="https://github.com/hassaniftikhar1/iftikhar-vector/tree/feature/local-research-terminal#run-locally">Open local setup instructions</a></p>
          </Panel></>:<>
          <div className="page-title"><div><div className="eyebrow">RESEARCH TERMINAL</div><h1>{page==="overview"?"Market overview":"Market explorer"}</h1>
            <p>{page==="overview"?"Your sample watchlist at a glance.":"Search the illustrative company universe and edit your watchlist."}</p></div></div>
          <div className="metrics-grid">
            <div className="metric-card"><div className="metric-label">Watchlist</div><div className="metric-value">{watch.length}</div><div className="metric-detail">Selected companies</div></div>
            <div className="metric-card"><div className="metric-label">Universe</div><div className="metric-value">{samples.length}</div><div className="metric-detail">Illustrative companies</div></div>
            <div className="metric-card"><div className="metric-label">Data source</div><div className="metric-value">Demo</div><div className="metric-detail">Synthetic fixture</div></div>
            <div className="metric-card"><div className="metric-label">Connection</div><div className="metric-value">Offline</div><div className="metric-detail">No live feed</div></div>
          </div>
          <div className="two-col">
            <Panel title={page==="overview"?"Watchlist":"Companies"} subtitle="Synthetic USD prices · not market quotes">
              {page==="explorer"&&<label className="field"><span>Search companies</span><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Ticker or company"/></label>}
              <div className="watch-list">{rows.map(s=><div className="watch-row" key={s.symbol}>
                <button className="preview-select" onClick={()=>setSelected(s.symbol)}><SecurityMark symbol={s.symbol}/><span className="watch-name"><strong>{s.symbol}</strong><small>{s.name}</small></span></button>
                <span className="watch-price"><strong>{money(s.price)}</strong><small className={s.change>=0?"positive":"negative"}>{s.change>=0?"+":""}{(s.change/(s.price-s.change)*100).toFixed(2)}%</small></span>
                {page==="explorer"&&<Button variant="ghost" onClick={()=>toggle(s.symbol)}>{watch.includes(s.symbol)?"Remove":"Add"}</Button>}
              </div>)}</div>
              {rows.length===0&&<p className="muted">No matching companies.</p>}
              {page==="overview"&&<div className="panel-foot"><span>Manage your sample list</span><button onClick={()=>setPage("explorer")}>Open explorer</button></div>}
            </Panel>
            <Panel title="Company details" subtitle="Illustrative profile">
              <div className="watch-row"><SecurityMark symbol={company.symbol}/><span className="watch-name"><strong>{company.name}</strong><small>{company.symbol} · {company.sector}</small></span></div>
              <p className="muted">Sample price</p><div className="chart-price">{money(company.price)}</div>
              <p className="muted">Synthetic fixture for interface testing. No current market information is shown.</p>
              <p><Button variant="ghost" onClick={()=>toggle(company.symbol)}>{watch.includes(company.symbol)?"Remove from watchlist":"Add to watchlist"}</Button></p>
            </Panel>
          </div>
          {storageError&&<p role="status" className="muted">Browser storage is unavailable. Changes last only for this visit.</p>}
        </>}
      </main>
    </div>
  </div>;
}
