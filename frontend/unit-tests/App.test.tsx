import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import App from "../src/App";

const quote = {symbol:"AAPL", price:100, previous_close:98, mode:"demo", source:"Synthetic demo", event_time:"2026-01-01", currency:"USD"};
const security = {symbol:"AAPL",name:"Apple",sector:"Technology"};
const company = {...security,quote,history:[],metrics:{},financial:{},facts:null};
const portfolio = {cash:0,contributions:0,realised:0,dividends:0,positions:[],transactions:[],total:0,profit:0,market_value:0};
class TestSocket {
  onopen: (()=>void)|null = null;
  onmessage: ((e:{data:string})=>void)|null = null;
  onclose: (()=>void)|null = null;
  onerror: (()=>void)|null = null;
  constructor() { queueMicrotask(()=>this.onmessage?.({data:JSON.stringify({quotes:[quote],connection:"demo"})})); }
  close() {}
}
beforeEach(()=>{
  location.hash="";
  vi.stubGlobal("WebSocket",TestSocket);
  vi.stubGlobal("fetch",vi.fn(async (url:string, options?:RequestInit)=>{
    const path=url.replace("/api/v1","");
    let data:unknown = {};
    if(path==="/status") data={mode:"demo",connection:"demo",watchlist_limit:50,universe_count:1};
    else if(path==="/symbols") data=[security];
    else if(path.startsWith("/company/")) data=company;
    else if(path==="/screener") data=[{...company,score:null,coverage:0,score_parts:{},comparison:"universe"}];
    else if(path==="/portfolio") data=portfolio;
    else if(path==="/watchlist") data=[quote];
    else if(path==="/wealth") data=[{year:1,value:1100,real:1078,contributed:1000},{year:2,value:1210,real:1163,contributed:1000}];
    else if(path==="/alerts") data=[];
    void options;
    return {ok:true,json:async()=>data};
  }));
});
afterEach(()=>{cleanup();vi.unstubAllGlobals();});
describe("local research workspace",()=>{
  it("renders clearly labelled demo data and opens the watchlist editor",async()=>{
    render(<App/>);
    await waitFor(()=>expect(screen.getAllByText(/Apple/).length).toBeGreaterThan(0));
    fireEvent.click(screen.getByText("Edit watchlist"));
    expect(screen.getByPlaceholderText(/Search ticker or company/)).toBeTruthy();
    fireEvent.click(screen.getByText("Save watchlist"));
    await waitFor(()=>expect(screen.queryByPlaceholderText(/Search ticker or company/)).toBeNull());
  });
  it("navigates to the wealth simulator and calculates a projection",async()=>{
    render(<App/>);
    fireEvent.click(screen.getByText("Wealth simulator"));
    await waitFor(()=>expect(screen.getByText("Projection assumptions")).toBeTruthy());
    fireEvent.click(screen.getByText("Calculate projection"));
    await waitFor(()=>expect(screen.getByText("Wealth projection")).toBeTruthy());
  });
  it("opens local live-feed setup and clears key fields on submission",async()=>{
    render(<App/>);
    await waitFor(()=>expect(screen.getByText("Set up live data")).toBeTruthy());
    fireEvent.click(screen.getByText("Set up live data"));
    const key=screen.getByLabelText("Alpaca key ID") as HTMLInputElement;
    const secret=screen.getByLabelText("Alpaca secret key") as HTMLInputElement;
    fireEvent.change(key,{target:{value:"testkey123"}});
    fireEvent.change(secret,{target:{value:"testsecret123"}});
    fireEvent.click(screen.getByText("Verify and connect"));
    await waitFor(()=>expect(screen.getByText(/credentials verified and saved locally/)).toBeTruthy());
    expect(key.value).toBe("");
    expect(secret.value).toBe("");
    expect(fetch).toHaveBeenCalledWith("/api/v1/settings/alpaca",expect.objectContaining({method:"POST"}));
  });
});
