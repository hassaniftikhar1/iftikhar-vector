import { previewData } from "./preview-data";
import type { Company, Quote, ScreenRow, Security } from "./api";

const storageKey = "iftikhar-vector-preview-watchlist-v1";
const universe = previewData.universe as Security[];
const companies = previewData.companies as unknown as Record<string, Omit<Company,"history"> & {history:number[][]}>;
const scores = previewData.scores as unknown as ScreenRow[];
let watch = ["AAPL","MSFT","NVDA","AMZN"];
try {
  const saved:unknown = JSON.parse(localStorage.getItem(storageKey) || "null");
  if (Array.isArray(saved)) watch = [...new Set(saved.filter((s):s is string=>typeof s==="string" && s in companies))];
} catch { /* Browser storage is optional. */ }

function quote(s:string):Quote { return companies[s].quote; }
function company(s:string):Company {
  const c=companies[s];
  if (!c) throw new Error("This symbol is not in the synthetic preview universe.");
  return {...c, history:c.history.map(([close,open,high,low],i)=>({
    day:previewData.days[i],close,open,high,low,volume:null,source:"Synthetic demo",adjustment:"synthetic"
  }))};
}
export function previewApi(path:string, method="GET", body?:unknown):unknown {
  if(method==="PUT" && path==="/watchlist") {
    const symbols=(body as {symbols?:unknown})?.symbols;
    if(!Array.isArray(symbols) || symbols.length>30 || symbols.some(s=>typeof s!=="string" || !(s in companies)))
      throw new Error("Choose symbols from the sample universe.");
    watch=[...new Set(symbols as string[])];
    try { localStorage.setItem(storageKey,JSON.stringify(watch)); } catch { /* Session only. */ }
    return watch.map(quote);
  }
  if(method!=="GET") throw new Error("This action requires the private local terminal. No credentials are accepted in the public preview.");
  if(path==="/status") return {mode:"demo",connection:"demo",market_provider:"Synthetic demo",market_configured:false,
    finnhub_configured:false,sec_configured:false,watchlist_limit:30,universe_count:universe.length};
  if(path==="/symbols") return universe;
  if(path==="/watchlist") return watch.map(quote);
  if(path==="/screener") return scores;
  if(path.startsWith("/company/")) return company(decodeURIComponent(path.slice(9)).toUpperCase());
  if(path==="/portfolio") return {cash:0,contributions:0,realised:0,dividends:0,positions:[],transactions:[],
    total:null,profit:null,market_value:null,risk:null};
  if(path==="/alerts" || path==="/models") return [];
  throw new Error("This action requires the private local terminal.");
}
