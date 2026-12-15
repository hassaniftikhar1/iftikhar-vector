import { afterEach, expect, test } from "vitest";
import { cleanup, render, screen, fireEvent } from "@testing-library/react";
import Preview from "../src/Preview";

afterEach(()=>{ cleanup(); localStorage.clear(); });
test("preview labels synthetic data and saves watchlist edits", ()=>{
  render(<Preview/>);
  expect(screen.getByText(/All prices and changes are synthetic/)).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Open explorer"}));
  fireEvent.change(screen.getByPlaceholderText("Ticker or company"),{target:{value:"Visa"}});
  expect(screen.getByText("Visa")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Add"}));
  expect(JSON.parse(localStorage.getItem("iftikhar-vector-preview-watchlist-v1")||"[]")).toContain("V");
});
test("public settings never requests credentials", ()=>{
  render(<Preview/>);
  const buttons=screen.getAllByRole("button",{name:"Settings"});
  fireEvent.click(buttons[0]);
  expect(screen.getByText("Connect live market data")).toBeTruthy();
  expect(screen.queryByLabelText(/secret key/i)).toBeNull();
});
