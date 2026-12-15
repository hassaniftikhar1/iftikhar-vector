import { afterEach, expect, test, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";

afterEach(()=>{cleanup();vi.unstubAllEnvs();vi.unstubAllGlobals();localStorage.clear();location.hash="";});

test("public workspace navigates without a backend or credential entry", async()=>{
  vi.stubEnv("VITE_VECTOR_PREVIEW","true");
  const fetchMock=vi.fn();
  vi.stubGlobal("fetch",fetchMock);
  const {default:App}=await import("../src/App");
  location.hash="";
  render(<App/>);
  await waitFor(()=>expect(screen.getByText(/Public preview · All prices/)).toBeTruthy());
  await waitFor(()=>expect(screen.getAllByText(/Apple/).length).toBeGreaterThan(0));
  fireEvent.click(screen.getByRole("button",{name:"Stock screener"}));
  await waitFor(()=>expect(screen.getByRole("heading",{name:"Stock screener"})).toBeTruthy());
  fireEvent.click(screen.getByRole("button",{name:"Company research"}));
  await waitFor(()=>expect(screen.getByRole("heading",{name:"Company research"})).toBeTruthy());
  fireEvent.click(within(screen.getByRole("navigation",{name:"Main navigation"})).getByRole("button",{name:"Settings"}));
  expect(screen.getByRole("heading",{name:"Live market connection"})).toBeTruthy();
  expect(screen.queryByLabelText("Alpaca secret key")).toBeNull();
  expect(fetchMock).not.toHaveBeenCalled();
});
