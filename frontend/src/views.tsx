import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { api, publicPreview, money, number, pct, tone, type Alert, type Company, type News, type Portfolio, type Quote, type ScreenRow, type Security, type Status } from "./api";
import { Button, Chart, Empty, Field, MetricCard, Notice, Panel, QuoteBadge, SecurityMark, Tag, useAction, useLoad } from "./components";
import { Icon } from "./icons";

const titles:Record<string,[string,string,string]> = {
  company:["Company research","Review market data, financial statements and research signals.","SECURITY PROFILE"],
  technical:["Technical analysis","Inspect indicators and price-based risk using available daily history.","PRICE RESEARCH"],
  fundamental:["Fundamentals","Review reported financial inputs and their filing dates.","FINANCIAL STATEMENTS"],
  valuation:["Valuation","Explore discounted cash flow assumptions and sensitivity.","VALUATION LAB"],
  forecast:["Forecasts","Explore historical bootstrap scenarios and their uncertainty.","SCENARIO RESEARCH"],
  backtest:["Backtesting","Test simple long-or-cash rules with next-close execution.","STRATEGY LAB"],
  wealth:["Wealth simulator","Model contributions, compounding, inflation and fees.","LONG-TERM PLANNING"],
  portfolio:["Portfolio","Track your local ledger, positions and cash flows.","PORTFOLIO WORKSPACE"],
  news:["Market news","Read linked company headlines and SEC filing updates.","NEWS INTELLIGENCE"],
  alerts:["Alerts","Monitor price thresholds while the local backend is running.","MONITORING"],
  assistant:["Local AI","Ask a local Ollama model about available research evidence.","RESEARCH ASSISTANT"],
  settings:["Settings","Manage local data imports and provider configuration.","WORKSPACE SETTINGS"]
};
const compact=(v:number|null|undefined)=>v==null?"—":new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",notation:"compact",maximumFractionDigits:2}).format(v);
const formNum=(d:FormData,k:string)=>Number(d.get(k));
const formStr=(d:FormData,k:string)=>String(d.get(k)||"").trim();
function Input({name,value,step="any",min,required=true}:{name:string;value:number|string;step?:string;min?:number;required?:boolean}) {
  return <input name={name} type="number" defaultValue={value} step={step} min={min} required={required}/>;
}
function ActionError({error}:{error:string}) {return error?<Notice kind="error">{error}</Notice>:null;}
function Heading({page,children}:{page:string;children?:ReactNode}) {
  const [title,subtitle,kicker]=titles[page]||["Research","","RESEARCH"];
  return <div className="page-title"><div><div className="eyebrow"><span className="eyeline"/> {kicker}</div><h1>{title}</h1><p>{subtitle}</p></div>{children}</div>;
}
function SymbolPicker({selected,select,universe}:{selected:string;select:(s:string)=>void;universe:Security[]}) {
  const [value,setValue]=useState(selected);
  return <form className="symbol-picker" onSubmit={e=>{e.preventDefault();if(value.trim())select(value.trim().toUpperCase());}}>
    <input aria-label="Ticker symbol" value={value} onChange={e=>setValue(e.target.value.toUpperCase())} list="symbol-options" maxLength={12} required/>
    <datalist id="symbol-options">{universe.map(s=><option key={s.symbol} value={s.symbol}>{s.name}</option>)}</datalist>
    <Button type="submit" variant="secondary">Load</Button>
  </form>;
}

export function ResearchViews({page,selected,select,universe,company,companyError,status,portfolio,refresh,open}:{
  page:string;selected:string;select:(s:string)=>void;universe:Security[];company:Company|null;companyError:string;
  status:Status|null;portfolio:Portfolio|null;refresh:()=>void;open:(s:string,p?:string)=>void;
}) {
  const picker=["company","technical","fundamental","valuation","forecast","backtest","news","assistant"].includes(page);
  return <>
    <Heading page={page}>{picker&&<SymbolPicker key={selected} selected={selected} select={select} universe={universe}/>}</Heading>
    {companyError&&picker&&<Notice kind="error">{companyError}</Notice>}
    {page==="company"&&<CompanyView company={company} refresh={refresh} open={open}/>}
    {page==="technical"&&<Technical company={company}/>}
    {page==="fundamental"&&<Fundamentals company={company} refresh={refresh}/>}
    {page==="valuation"&&<Valuation company={company}/>}
    {page==="forecast"&&<ForecastView symbol={selected}/>}
    {page==="backtest"&&<Backtest symbol={selected}/>}
    {page==="wealth"&&<Wealth/>}
    {page==="portfolio"&&<PortfolioView portfolio={portfolio} refresh={refresh} universe={universe}/>}
    {page==="news"&&<NewsView symbol={selected}/>}
    {page==="alerts"&&<Alerts selected={selected} refresh={refresh}/>}
    {page==="assistant"&&<Assistant symbol={selected}/>}
    {page==="settings"&&<Settings status={status} refresh={refresh}/>}
  </>;
}

function CompanyView({company:c,refresh,open}:{company:Company|null;refresh:()=>void;open:(s:string,p?:string)=>void}) {
  const scores=useLoad<ScreenRow[]>("/screener");
  const score=scores.data?.find(r=>r.symbol===c?.symbol);
  if(!c)return <Empty>Loading company research…</Empty>;
  return <><Panel className="identity-panel"><div className="identity"><SecurityMark symbol={c.symbol}/><div><h2>{c.name}</h2><p>{c.symbol} · {c.sector}</p></div><div className="identity-price"><strong>{money(c.quote.price)}</strong><QuoteBadge q={c.quote}/></div></div>
    <div className="data-grid"><Data label="Previous close · USD" value={money(c.quote.previous_close)}/>
      <Data label="Open · USD" value={money(c.quote.open)}/><Data label="High · USD" value={money(c.quote.high)}/><Data label="Low · USD" value={money(c.quote.low)}/></div>
    <div className="panel-foot">{c.quote.source||"No source"} · {c.quote.event_time||"No timestamp"} · {c.quote.currency||"USD"}</div></Panel>
    <Panel title="Price history" subtitle={c.history.length?`${c.history.at(-1)?.source} · ${c.history.at(-1)?.day} · USD`:"No history available"}><Chart values={c.history.map(b=>b.close)} labels={c.history.map(b=>b.day)}/></Panel>
    <div className="two-col"><Panel title="Research snapshot" subtitle="Derived from available inputs"><div className="data-grid">
      <Data label="Return over history" value={pct(c.metrics.return)}/><Data label="Annualised volatility" value={pct(c.metrics.volatility)}/>
      <Data label="Return on equity" value={pct(c.financial.roe)}/><Data label="FCF yield" value={pct(c.financial.fcf_yield)}/>
    </div></Panel><Panel title="Research tools" subtitle="Open a focused analysis"><div className="quick-links">
      {[["technical","Technical analysis"],["fundamental","Fundamentals"],...(!publicPreview?[["valuation","Valuation"],["forecast","Forecast scenarios"]]:[])].map(([p,l])=><button key={p} onClick={()=>open(c.symbol,p)}>{l}<Icon name="chevron" size={16}/></button>)}</div></Panel></div>
    <Panel title="Factor breakdown" subtitle={score?`Percentiles against the ${score.comparison}`:"No comparison available"}>
      <div className="data-grid">{[["quality","Quality · 30%"],["value","Value · 25%"],["growth","Growth · 20%"],["momentum","Momentum · 15%"],["risk","Risk · 10%"]].map(([key,label])=>
        <Data key={key} label={label} value={number(score?.score_parts[key],1)}/>)}</div>
      <div className="panel-foot">Composite scores require all five factors. Missing inputs remain unavailable.</div>
    </Panel>
    <Fundamentals company={c} refresh={refresh} compact/>
  </>;
}
function Data({label,value}:{label:string;value:ReactNode}) {return <div className="data-item"><small>{label}</small><strong>{value}</strong></div>;}
function Technical({company:c}:{company:Company|null}) {
  if(!c)return <Empty>Loading…</Empty>;
  const m=c.metrics;
  return <><div className="metrics-grid"><MetricCard label="RSI 14" value={number(m.rsi14,1)} detail="Wilder smoothing" icon="pulse"/>
    <MetricCard label="SMA 200" value={money(m.sma200)} detail="200 daily closes" icon="chart"/>
    <MetricCard label="Volatility" value={pct(m.volatility)} detail="Annualised, 252 sessions" icon="forecast"/>
    <MetricCard label="Max drawdown" value={pct(m.max_drawdown)} detail="Available price history" icon="shield"/></div>
    <Panel title={`${c.symbol} price series`} subtitle={c.history.at(-1)?.source||"Import daily closes in Settings"}><Chart values={c.history.map(b=>b.close)} labels={c.history.map(b=>b.day)}/></Panel>
    <Panel title="Indicators" subtitle="Calculated from the available daily closes"><div className="data-grid">
      <Data label="SMA 20" value={money(m.sma20)}/><Data label="SMA 50" value={money(m.sma50)}/><Data label="SMA 200" value={money(m.sma200)}/>
      <Data label="MACD 12/26" value={number(m.macd)}/><Data label="MACD signal" value={number(m.macd_signal)}/>
      <Data label="ATR 14" value={money(m.atr14)}/><Data label="ADX 14" value={number(m.adx14)}/>
      <Data label="EMA 50" value={money(m.ema50)}/><Data label="Bollinger upper" value={money(m.bollinger_upper)}/><Data label="Bollinger lower" value={money(m.bollinger_lower)}/><Data label="Sharpe · 0% risk-free" value={number(m.sharpe)}/><Data label="Sortino · 0% target" value={number(m.sortino)}/>
    </div></Panel></>;
}
function Fundamentals({company:c,refresh,compact:small=false}:{company:Company|null;refresh:()=>void;compact?:boolean}) {
  const act=useAction();
  if(!c)return <Empty>Loading…</Empty>;
  return <Panel title={small?"Financial statements":"Reported financials"} subtitle={c.facts?`Source · ${c.facts.source}`:"No financial statements loaded"}
    action={!publicPreview&&<Button variant="secondary" disabled={act.busy} onClick={()=>act.run(()=>api(`/company/${c.symbol}/refresh`,"POST"),()=>refresh())}><Icon name="refresh" size={15}/> Fetch SEC facts</Button>}>
    <ActionError error={act.error}/>
    {c.facts?<div className="table-scroll"><table><thead><tr><th>Metric</th><th>Latest annual value</th><th>Period end</th><th>Filed</th></tr></thead><tbody>
      {Object.entries(c.facts.metrics).map(([k,arr])=><tr key={k}><td className="capitalize">{k.replaceAll("_"," ")}</td><td>{arr[0]?(k==="shares"?new Intl.NumberFormat("en-US",{notation:"compact"}).format(arr[0].value):compact(arr[0].value)):"—"}</td><td>{arr[0]?.end||"—"}</td><td>{arr[0]?.filed||"—"}</td></tr>)}
    </tbody></table></div>:<Empty>Configure SEC_USER_AGENT in backend/.env to fetch public filings.</Empty>}
    <div className="panel-foot">Annual values may differ across filing definitions. Check the original filing before using derived ratios.</div>
  </Panel>;
}

type DcfResult={enterprise_value:number;equity_value:number;value_per_share:number;projected_fcf:number[];sensitivity?:{growth:number;discount:number;value:number}[]};
function Valuation({company:c}:{company:Company|null}) {
  const [result,setResult]=useState<DcfResult|null>(null);
  const a=useAction();
  function submit(e:FormEvent<HTMLFormElement>) {
    e.preventDefault();const d=new FormData(e.currentTarget);
    a.run(()=>api<DcfResult>("/valuation","POST",{fcf:formNum(d,"fcf"),growth:formNum(d,"growth")/100,discount:formNum(d,"discount")/100,
      terminal_growth:formNum(d,"terminal")/100,shares:formNum(d,"shares"),net_debt:formNum(d,"debt")}),setResult);
  }
  return <div className="two-col"><Panel title="DCF assumptions" subtitle="Five-year free cash flow to the firm model">
    <form className="form-grid" onSubmit={submit} key={c?.symbol}>
      <Field label="Annual FCFF (USD)"><Input name="fcf" value={""} min={0}/></Field>
      <Field label="Shares outstanding"><Input name="shares" value={c?.financial.shares||""} min={0}/></Field>
      <Field label="Growth (%)"><Input name="growth" value={5}/></Field>
      <Field label="Discount rate (%)"><Input name="discount" value={10}/></Field>
      <Field label="Terminal growth (%)"><Input name="terminal" value={2}/></Field>
      <Field label="Net debt (USD)"><Input name="debt" value={0}/></Field>
      <div className="form-full"><Button type="submit" disabled={a.busy}>Calculate valuation</Button></div>
    </form><ActionError error={a.error}/></Panel>
    <Panel title="Valuation result" subtitle="Scenario estimate · assumptions are editable">
      {result?<><div className="big-result">{money(result.value_per_share)}<small>Estimated value per share</small></div>
        <div className="data-grid"><Data label="Enterprise value" value={compact(result.enterprise_value)}/><Data label="Equity value" value={compact(result.equity_value)}/><Data label="Market price" value={money(c?.quote.price)}/></div>
        <Chart values={result.projected_fcf} labels={["Year 1","Year 2","Year 3","Year 4","Year 5"]}/>
        <div className="data-grid"><Data label="Implied upside" value={c?.quote.price?pct(result.value_per_share/c.quote.price-1):"—"}/>
          <Data label="Margin of safety" value={result.value_per_share>0&&c?.quote.price?pct(1-c.quote.price/result.value_per_share):"—"}/></div>
        {result.sensitivity&&<div className="table-scroll"><table><thead><tr><th>Growth</th><th>Discount</th><th>Value / share</th></tr></thead><tbody>
          {result.sensitivity.map((v,i)=><tr key={i}><td>{pct(v.growth)}</td><td>{pct(v.discount)}</td><td>{money(v.value)}</td></tr>)}</tbody></table></div>}</>:<Empty>Enter assumptions and calculate to see the estimate.</Empty>}
      <Notice>DCF is highly sensitive to growth and discount rates. Default inputs are illustrative when company data is missing.</Notice>
    </Panel></div>;
}

type Band={month:number;p05:number;p50:number;p95:number};
function ForecastView({symbol}:{symbol:string}) {
  const [result,setResult]=useState<{bands:Band[];observations:number;method:string}|null>(null);
  const [years,setYears]=useState(5);const a=useAction();
  return <><Panel title="Bootstrap scenario" subtitle="Monthly historical returns resampled with replacement">
    <div className="toolbar"><Field label="Horizon"><select value={years} onChange={e=>setYears(Number(e.target.value))}>{[1,3,5,10].map(n=><option value={n} key={n}>{n} years</option>)}</select></Field>
      <Button disabled={a.busy} onClick={()=>a.run(()=>api<typeof result>("/forecast","POST",{symbol,years}),setResult)}>Run simulation</Button></div>
    <ActionError error={a.error}/>{result?<><div className="data-grid">
      {([["Bear · 5th percentile",result.bands.at(-1)?.p05],["Median",result.bands.at(-1)?.p50],["Bull · 95th percentile",result.bands.at(-1)?.p95]] as const).map(([l,v])=><Data key={l} label={l} value={money(v)}/>)}</div>
      <Chart values={result.bands.map(b=>b.p50)} labels={result.bands.map(b=>`${b.month/12}Y`)}/><p className="muted">{result.method} {result.observations} monthly observations.</p></>:<Empty>Run a scenario using at least 13 monthly closes.</Empty>}
  </Panel><Notice>Percentiles describe simulated outcomes under the model. They do not predict future prices.</Notice></>;
}
type BacktestResult={equity:number[];metrics:Record<string,number|null>;trades:number;assumptions:string;benchmark?:{metrics:Record<string,number|null>}};
function Backtest({symbol}:{symbol:string}) {
  const [result,setResult]=useState<BacktestResult|null>(null);const a=useAction();
  function submit(e:FormEvent<HTMLFormElement>){e.preventDefault();const d=new FormData(e.currentTarget);
    a.run(()=>api<BacktestResult>("/backtest","POST",{symbol,strategy:formStr(d,"strategy"),cost_bps:formNum(d,"cost")}),setResult);}
  return <><Panel title="Strategy configuration" subtitle="One security · long or cash">
    <form className="form-grid" onSubmit={submit}><Field label="Strategy"><select name="strategy"><option value="sma200">SMA 200 trend</option><option value="momentum">Six-month momentum</option><option value="hold">Buy and hold</option></select></Field>
      <Field label="Trading cost (basis points)"><Input name="cost" value={10} min={0}/></Field><div className="form-full"><Button type="submit" disabled={a.busy}>Run backtest</Button></div></form><ActionError error={a.error}/>
    </Panel>{result&&<Panel title="Backtest results" subtitle={`${result.trades} trades`}>
      <div className="data-grid"><Data label="Total return" value={pct(result.metrics.return)}/><Data label="Volatility" value={pct(result.metrics.volatility)}/><Data label="Max drawdown" value={pct(result.metrics.max_drawdown)}/><Data label="Sharpe" value={number(result.metrics.sharpe)}/></div>
      {result.benchmark&&<div className="data-grid"><Data label="Buy-and-hold return" value={pct(result.benchmark.metrics.return)}/><Data label="Buy-and-hold drawdown" value={pct(result.benchmark.metrics.max_drawdown)}/></div>}
      <Chart values={result.equity} currency={false}/><Notice>{result.assumptions}</Notice></Panel>}
  </>;
}
type WealthPoint={year:number;value:number;real:number;contributed:number};
function Wealth(){
  const [points,setPoints]=useState<WealthPoint[]|null>(null);
  const [scenarios,setScenarios]=useState<{label:string;rate:number;value:number}[]>([]);const a=useAction();
  function submit(e:FormEvent<HTMLFormElement>){e.preventDefault();const d=new FormData(e.currentTarget);
    const base={initial:formNum(d,"initial"),monthly:formNum(d,"monthly"),years:formNum(d,"years"),
      annual_return:formNum(d,"return")/100,inflation:formNum(d,"inflation")/100,fee:formNum(d,"fee")/100,contribution_growth:formNum(d,"increase")/100};
    a.run(async()=>{
      const rates=[Math.max(-.99,base.annual_return-.03),base.annual_return,Math.min(2,base.annual_return+.03)];
      const results=await Promise.all(rates.map(rate=>api<WealthPoint[]>("/wealth","POST",{...base,annual_return:rate})));
      return {points:results[1],scenarios:results.map((r,i)=>({label:["Bear","Base","Bull"][i],rate:rates[i],value:r.at(-1)?.value||0}))};
    },r=>{setPoints(r.points);setScenarios(r.scenarios);});}
  return <><Panel title="Projection assumptions"><form className="form-grid" onSubmit={submit}>
    {([["initial","Initial capital (USD)",1000],["monthly","Monthly contribution (USD)",250],["years","Years",20],["return","Annual return (%)",7],["inflation","Inflation (%)",2],["fee","Annual fee (%)",.2],["increase","Contribution increase (%)",2]] as const).map(([n,l,v])=><Field key={n} label={l}><Input name={n} value={v} step={n==="years"?"1":"any"}/></Field>)}
    <div className="form-full"><Button type="submit" disabled={a.busy}>Calculate projection</Button></div></form><ActionError error={a.error}/></Panel>
    {points&&<Panel title="Wealth projection" subtitle="Hypothetical annual values"><div className="data-grid"><Data label="Final nominal value" value={money(points.at(-1)?.value,0)}/><Data label="Inflation-adjusted" value={money(points.at(-1)?.real,0)}/><Data label="Contributed" value={money(points.at(-1)?.contributed,0)}/></div>
      <Chart values={points.map(p=>p.value)} labels={points.map(p=>`Year ${p.year}`)}/>
      <div className="data-grid">{scenarios.map(s=><Data key={s.label} label={`${s.label} · ${pct(s.rate)} assumed`} value={money(s.value,0)}/>)}</div>
      <p className="muted">Bear and bull use the base return minus or plus 3 percentage points, within supported limits.</p></Panel>}
  </>;
}

function PortfolioView({portfolio:p,refresh,universe}:{portfolio:Portfolio|null;refresh:()=>void;universe:Security[]}) {
  const a=useAction();const [kind,setKind]=useState("deposit");
  function submit(e:FormEvent<HTMLFormElement>){e.preventDefault();const d=new FormData(e.currentTarget);
    a.run(()=>api("/portfolio/transactions","POST",{day:formStr(d,"day"),kind,symbol:formStr(d,"symbol").toUpperCase(),
      quantity:formNum(d,"quantity")||0,price:formNum(d,"price")||0,amount:formNum(d,"amount")||0,fee:formNum(d,"fee")||0}),()=>refresh());}
  const sectors=new Map<string,number>();
  for(const pos of p?.positions||[]){const sector=universe.find(s=>s.symbol===pos.symbol)?.sector||"Unknown";sectors.set(sector,(sectors.get(sector)||0)+(pos.market_value||0));}
  return <><div className="metrics-grid"><MetricCard label="Portfolio value" value={money(p?.total,0)} detail="Marked positions and cash" icon="brief"/>
    <MetricCard label="Cash" value={money(p?.cash,0)} detail="Available balance" icon="value"/><MetricCard label="Net profit" value={money(p?.profit,0)} detail="Value less net contributions" icon="chart"/>
    <MetricCard label="Realised P/L" value={money(p?.realised,0)} detail="FIFO, including fees" icon="layers"/></div>
    <Panel title="Add ledger entry" subtitle="Long-only FIFO accounting in USD"><form className="form-grid" onSubmit={submit}>
      <Field label="Type"><select value={kind} onChange={e=>setKind(e.target.value)}>{["deposit","withdrawal","buy","sell","dividend"].map(k=><option key={k}>{k}</option>)}</select></Field>
      <Field label="Date"><input type="date" name="day" required defaultValue={new Date().toISOString().slice(0,10)}/></Field>
      {["buy","sell","dividend"].includes(kind)&&<Field label="Ticker"><input name="symbol" required placeholder="AAPL" maxLength={12}/></Field>}
      {["buy","sell"].includes(kind)?<><Field label="Shares"><Input name="quantity" value={1} min={0}/></Field><Field label="Price per share"><Input name="price" value={0} min={0}/></Field><Field label="Trading fee"><Input name="fee" value={0} min={0}/></Field></>
        :<Field label="Amount (USD)"><Input name="amount" value={0} min={0}/></Field>}
      <div className="form-full"><Button type="submit" disabled={a.busy}>Add entry</Button></div></form><ActionError error={a.error}/></Panel>
    <Panel title="Positions" subtitle="Current holdings"><div className="table-scroll"><table><thead><tr><th>Symbol</th><th>Shares</th><th>Avg cost</th><th>Value</th><th>Unrealised</th></tr></thead>
      <tbody>{p?.positions.map(x=><tr key={x.symbol}><td>{x.symbol}</td><td>{number(x.quantity,4)}</td><td>{money(x.average_cost)}</td><td>{money(x.market_value)}</td><td className={tone(x.unrealised)}>{money(x.unrealised)}</td></tr>)}</tbody></table></div>
      {!p?.positions.length&&<Empty>No positions yet. Record a deposit and a buy to begin.</Empty>}</Panel>
    {sectors.size>0&&<Panel title="Sector exposure" subtitle="Share of marked securities"><div className="allocation">{[...sectors].map(([s,v])=><div key={s}><span>{s}</span><div className="bar-track"><i style={{width:p?.market_value?`${v/p.market_value*100}%`:"0%"}}/></div><strong>{pct(p?.market_value?v/p.market_value:null)}</strong></div>)}</div></Panel>}
    {p?.risk&&<Panel title="Portfolio risk" subtitle="Fixed current weights · aligned historical closes">
      <div className="data-grid"><Data label="Annualised volatility" value={pct(p.risk.metrics.volatility)}/><Data label="Max drawdown" value={pct(p.risk.metrics.max_drawdown)}/>
        <Data label="Sharpe · 0% risk-free" value={number(p.risk.metrics.sharpe)}/></div>
      <div className="table-scroll"><table><thead><tr><th>Correlation</th>{p.risk.symbols.map(s=><th key={s}>{s}</th>)}</tr></thead>
        <tbody>{p.risk.correlation.map((row,i)=><tr key={i}><th>{p.risk?.symbols[i]}</th>{row.map((v,j)=><td key={j}>{number(v)}</td>)}</tr>)}</tbody></table></div>
      <p className="muted">{p.risk.method}</p></Panel>}
    <Panel title="Transaction ledger"><div className="table-scroll"><table><thead><tr><th>Date</th><th>Type</th><th>Symbol</th><th>Amount / shares</th><th>Action</th></tr></thead><tbody>
      {p?.transactions.map(t=><tr key={t.id}><td>{t.day}</td><td>{t.kind}</td><td>{t.symbol||"—"}</td><td>{t.quantity?number(t.quantity,4):money(t.amount)}</td>
        <td><button className="text-button" onClick={()=>{if(confirm("Delete this ledger entry? Subsequent entries must remain valid."))a.run(()=>api(`/portfolio/transactions/${t.id}`,"DELETE"),()=>refresh());}}>Delete</button></td></tr>)}</tbody></table></div></Panel>
  </>;
}

function NewsView({symbol}:{symbol:string}) {
  const [source,setSource]=useState<"finnhub"|"sec">("finnhub");
  const [items,setItems]=useState<News[]|null>(null);const a=useAction();
  function load(){a.run(()=>api<News[]>(`/news/${symbol}?source=${source}`),setItems);}
  return <Panel title={`${symbol} developments`} subtitle="Original headlines and filing links"
    action={<Button variant="secondary" disabled={a.busy} onClick={load}><Icon name="refresh" size={15}/> Fetch updates</Button>}>
    <div className="toolbar"><Field label="Source"><select value={source} onChange={e=>{setSource(e.target.value as "finnhub"|"sec");setItems(null);}}><option value="finnhub">Finnhub company news</option><option value="sec">SEC filings</option></select></Field></div>
    <ActionError error={a.error}/>{items?items.length? <div className="news-list">{items.map((n,i)=><a key={i} href={/^https?:\/\//i.test(n.url)?n.url:undefined} target="_blank" rel="noreferrer">
      <div><Tag>{n.source}</Tag> <small>{n.time}</small></div><strong>{n.title}</strong><span>Open source <Icon name="chevron" size={14}/></span></a>)}</div>:<Empty>No results returned.</Empty>:
      <Empty>Fetch news using a configured provider. SEC filings require an SEC user agent.</Empty>}
  </Panel>;
}

function Alerts({selected,refresh}:{selected:string;refresh:()=>void}) {
  const list=useLoad<Alert[]>("/alerts");const a=useAction();
  const [notifications,setNotifications]=useState(()=>localStorage.getItem("iv-notifications")==="on");
  useEffect(()=>{const timer=setInterval(()=>{api<Alert[]>("/alerts").then(list.setData).catch(()=>{});},10000);return()=>clearInterval(timer);},[list.setData]);
  function submit(e:FormEvent<HTMLFormElement>){e.preventDefault();const d=new FormData(e.currentTarget);
    a.run(()=>api<Alert[]>("/alerts","POST",{symbol:formStr(d,"symbol").toUpperCase(),direction:formStr(d,"direction"),threshold:formNum(d,"threshold")}),r=>{list.setData(r);refresh();});}
  return <><Panel title="Create price alert" subtitle="One-shot alerts trigger on the next qualifying quote">
    <form className="form-grid" onSubmit={submit}><Field label="Ticker"><input name="symbol" defaultValue={selected} required/></Field>
      <Field label="Condition"><select name="direction"><option value="above">At or above</option><option value="below">At or below</option></select></Field>
      <Field label="Price (USD)"><Input name="threshold" value={100} min={.0001}/></Field><div className="form-full"><Button type="submit" disabled={a.busy}>Create alert</Button></div></form><ActionError error={a.error}/>
    </Panel>
    <Panel title="Alert rules" subtitle="Backend must be running to monitor quotes" action={<Button variant="secondary" onClick={async()=>{
      if(!("Notification" in window)){a.setError("Browser notifications are unsupported.");return;}
      if(notifications){localStorage.removeItem("iv-notifications");setNotifications(false);return;}
      const permission=await Notification.requestPermission();setNotifications(permission==="granted");
      if(permission==="granted")localStorage.setItem("iv-notifications","on");
      if(permission!=="granted")a.setError("Browser notification permission was not granted.");
    }}><Icon name="bell" size={15}/> {notifications?"Disable notifications":"Enable notifications"}</Button>}>
      <ActionError error={list.error}/>{!list.data?.length?<Empty>No alerts configured.</Empty>:<div className="table-scroll"><table><thead><tr><th>Symbol</th><th>Condition</th><th>Status</th><th>Actions</th></tr></thead><tbody>
      {list.data.map(x=><tr key={x.id}><td>{x.symbol}</td><td>{x.direction} {money(x.threshold)}</td><td><Tag kind={x.triggered?"demo":"live"}>{x.triggered?"Triggered":"Armed"}</Tag></td>
        <td><button className="text-button" onClick={()=>a.run(()=>api<Alert[]>(`/alerts/${x.id}/reset`,"POST"),list.setData)}>Reset</button> · <button className="text-button" onClick={()=>a.run(()=>api<Alert[]>(`/alerts/${x.id}`,"DELETE"),list.setData)}>Delete</button></td></tr>)}
      </tbody></table></div>}
      <Button variant="ghost" onClick={list.reload}><Icon name="refresh" size={15}/> Check alerts</Button>
    </Panel></>;
}
function Assistant({symbol}:{symbol:string}) {
  const models=useLoad<string[]>("/models");const [model,setModel]=useState("");const [answer,setAnswer]=useState<{answer:string;sources:string[];notice:string}|null>(null);const a=useAction();
  function submit(e:FormEvent<HTMLFormElement>){e.preventDefault();const d=new FormData(e.currentTarget);
    a.run(()=>api<typeof answer>("/assistant","POST",{symbol,model:model||models.data?.[0],question:formStr(d,"question"),include_portfolio:d.get("portfolio")==="on"}),setAnswer);}
  return <Panel title="Research assistant" subtitle="Local Ollama inference using available company evidence">
    {models.error&&<Notice>Ollama is unavailable. Start a local Ollama server and install a local model. <button className="text-button" onClick={models.reload}>Retry</button></Notice>}
    <form className="stack-form" onSubmit={submit}>
      <Field label="Local model"><select value={model||models.data?.[0]||""} onChange={e=>setModel(e.target.value)} required>
        {!models.data?.length&&<option value="">No local models detected</option>}{models.data?.map(m=><option key={m}>{m}</option>)}</select></Field>
      <Field label={`Question about ${symbol}`}><textarea name="question" required maxLength={3000} placeholder="What are the main risks in the available financial data?"/></Field>
      <label className="checkbox"><input type="checkbox" name="portfolio"/> Include my local portfolio in the model context</label>
      <Button type="submit" disabled={a.busy||!models.data?.length}>{a.busy?"Thinking…":"Ask local model"}</Button>
    </form><ActionError error={a.error}/>
    {answer&&<div className="answer"><Tag>Model interpretation</Tag><p>{answer.answer}</p><small>{answer.notice} Sources · {answer.sources.filter(Boolean).join(", ")}</small></div>}
  </Panel>;
}

type FeedCheck={snapshot:Quote;connection:string;stream_trade:Quote|null;checked_at:string};
function LiveSetup({status,refresh}:{status:Status|null;refresh:()=>void}) {
  const action=useAction();
  const [check,setCheck]=useState<FeedCheck|null>(null);
  const [saved,setSaved]=useState(false);
  const [editing,setEditing]=useState(false);
  function connect(e:FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form=e.currentTarget, data=new FormData(form);
    const credentials={key_id:formStr(data,"key_id"),secret_key:formStr(data,"secret_key")};
    form.reset();setSaved(false);setCheck(null);
    action.run(()=>api<Status>("/settings/alpaca","POST",credentials),()=>{setSaved(true);setEditing(false);refresh();});
  }
  function verify(e:FormEvent<HTMLFormElement>) {
    e.preventDefault();const d=new FormData(e.currentTarget);
    setCheck(null);
    action.run(()=>api<FeedCheck>("/market/check","POST",{symbol:formStr(d,"ticker").toUpperCase()}),setCheck);
  }
  const active=status?.mode==="live"&&status.market_provider==="Alpaca IEX"&&status.market_configured;
  return <Panel title="Connect live market data" subtitle="Alpaca IEX · local, read-only market access">
    <div className="setup-steps"><div><span>01</span><strong>Generate paper API keys</strong><small>Use the Alpaca paper dashboard.</small></div>
      <div><span>02</span><strong>Connect locally</strong><small>Keys are saved in backend/.env.</small></div>
      <div><span>03</span><strong>Verify the feed</strong><small>Check a quote and stream status.</small></div></div>
    {(!active||editing)&&<form className="form-grid" onSubmit={connect}>
      <Field label="Alpaca key ID"><input name="key_id" type="password" autoComplete="off" spellCheck={false} minLength={8} required/></Field>
      <Field label="Alpaca secret key"><input name="secret_key" type="password" autoComplete="off" spellCheck={false} minLength={8} required/></Field>
      <div className="form-full"><Button type="submit" disabled={action.busy}>Verify and connect</Button>
        {editing&&<Button variant="ghost" onClick={()=>setEditing(false)}>Cancel</Button>}</div>
    </form>}
    {(!active||editing)&&<p className="muted">Enter keys only in this local terminal. The backend verifies them with Alpaca before saving them on this computer.</p>}
    {saved&&<Notice>Alpaca credentials verified and saved locally. The stream is starting.</Notice>}
    {active&&!editing&&<form className="toolbar" onSubmit={verify}>
      <Field label="Ticker to check"><input name="ticker" defaultValue="AAPL" maxLength={12} required/></Field>
      <Button type="submit" disabled={action.busy}>Check live feed</Button>
      <Button variant="ghost" onClick={()=>{setEditing(true);setSaved(false);setCheck(null);}}>Replace keys</Button>
    </form>}
    <ActionError error={action.error}/>
    {check&&<div className="feed-check"><div className="data-grid">
      <Data label="Snapshot price" value={money(check.snapshot.price)}/><Data label="Stream" value={check.connection}/>
      <Data label="Trade received" value={check.stream_trade?"Yes":"No recent trade"}/>
    </div><p className="muted">{check.snapshot.source} · {check.snapshot.currency} · {check.snapshot.event_time||"No trade timestamp"}</p>
      {!check.stream_trade&&<p className="muted">A snapshot can be available while the market is closed. Check again during market hours.</p>}</div>}
  </Panel>;
}

function Settings({status,refresh}:{status:Status|null;refresh:()=>void}) {
  const a=useAction();const [result,setResult]=useState("");
  async function importFile(e:FormEvent<HTMLFormElement>,kind:"history"|"universe"){
    e.preventDefault();const d=new FormData(e.currentTarget);const file=d.get("file");
    if(!(file instanceof File)||!file.size){a.setError("Choose a CSV file.");return;}
    a.run(async()=>{const csv=await file.text();return api<{count:number}>(`/${kind}/import`,"POST",kind==="history"?
      {csv,symbol:formStr(d,"symbol").toUpperCase(),source:formStr(d,"source"),adjustment:formStr(d,"adjustment")}:
      {csv,source:formStr(d,"source"),as_of:formStr(d,"as_of")});},r=>{setResult(`Imported ${r.count} rows.`);refresh();});
  }
  return <><LiveSetup status={status} refresh={refresh}/><Panel title="Data providers" subtitle="Configuration stays on your computer"><div className="data-grid">
    <Data label="Market mode" value={status?.mode||"Unknown"}/><Data label="Market provider" value={status?.market_provider||"Unknown"}/>
    <Data label="Market credentials" value={status?.market_configured?"Configured":"Missing"}/><Data label="Finnhub news token" value={status?.finnhub_configured?"Configured":"Missing"}/>
    <Data label="SEC user agent" value={status?.sec_configured?"Configured":"Missing"}/><Data label="Universe records" value={status?.universe_count||0}/>
  </div><Notice>Set VECTOR_MODE=live and VECTOR_PROVIDER=alpaca with your Alpaca key ID and secret, or select finnhub with FINNHUB_TOKEN, in backend/.env. Set SEC_USER_AGENT for SEC access. Restart after changes. Never commit the file.</Notice></Panel>
    {status?.market_provider==="Alpaca IEX"&&<Panel title="Alpaca IEX history" subtitle="Five years of available daily bars, split-adjusted">
      <form className="toolbar" onSubmit={e=>{e.preventDefault();const d=new FormData(e.currentTarget);a.run(()=>api<{count:number}>(`/history/${encodeURIComponent(formStr(d,"ticker").toUpperCase())}/alpaca`,"POST"),r=>{setResult(`Imported ${r.count} rows.`);refresh();});}}>
        <Field label="Ticker"><input name="ticker" required maxLength={12} placeholder="AAPL"/></Field>
        <Button type="submit" disabled={a.busy||!status.market_configured}>Fetch IEX history</Button></form>
      <Notice>This replaces the ticker's local history. IEX covers one exchange and can have gaps. Current sessions are excluded.</Notice></Panel>}
    <div className="two-col"><Panel title="Import price history" subtitle="CSV columns · date, close, optional volume">
      <form className="stack-form" onSubmit={e=>importFile(e,"history")}><Field label="Ticker"><input name="symbol" required placeholder="AAPL"/></Field>
        <Field label="Source and provenance"><input name="source" required placeholder="My licensed export"/></Field>
        <Field label="Adjustment"><select name="adjustment"><option value="split-adjusted">Split-adjusted</option><option value="total-return">Total return</option><option value="raw">Raw</option></select></Field>
        <Field label="CSV file"><input type="file" name="file" accept=".csv,text/csv" required/></Field><Button type="submit" disabled={a.busy}>Import history</Button></form>
    </Panel><Panel title="Import universe" subtitle="CSV columns · symbol, name, sector">
      <form className="stack-form" onSubmit={e=>importFile(e,"universe")}><Field label="Source"><input name="source" required placeholder="Permitted constituent list"/></Field>
        <Field label="As-of date"><input type="date" name="as_of" required/></Field><Field label="CSV file"><input type="file" name="file" accept=".csv,text/csv" required/></Field>
        <Notice>Import replaces the current universe. Verify your rights to use the file.</Notice><Button type="submit" disabled={a.busy}>Replace universe</Button></form>
    </Panel></div><ActionError error={a.error}/>{result&&<Notice>{result}</Notice>}
    {status?.yfinance_enabled&&<Panel title="Optional Yahoo history" subtitle="Unofficial personal research adapter">
      <form className="toolbar" onSubmit={e=>{e.preventDefault();const d=new FormData(e.currentTarget);a.run(()=>api<{count:number}>(`/history/${encodeURIComponent(formStr(d,"ticker").toUpperCase())}/fetch`,"POST"),r=>{setResult(`Imported ${r.count} rows.`);refresh();});}}>
        <Field label="Ticker"><input name="ticker" required maxLength={12} placeholder="AAPL"/></Field>
        <Button type="submit" disabled={a.busy}>Fetch 5 years</Button></form><ActionError error={a.error}/>
      <Notice>Use only when permitted by Yahoo's terms. This replaces any existing history for the selected symbol.</Notice></Panel>}
    <Panel title="Local AI" subtitle="Optional integration"><p className="muted">Start Ollama on 127.0.0.1:11434 and install a local model. The Local AI page lists available models. The app does not download models or use hosted AI APIs.</p></Panel>
  </>;
}
