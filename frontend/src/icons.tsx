import type { CSSProperties } from "react";

const paths: Record<string, React.ReactNode> = {
  grid: <><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></>,
  pulse: <><path d="M2 12h4l3-7 5 14 3-7h5"/></>,
  filter: <><path d="M3 5h18l-7 8v6l-4 2v-8z"/></>,
  search: <><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></>,
  brief: <><rect x="3" y="7" width="18" height="14" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18"/></>,
  news: <><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 8h5M7 12h10M7 16h10M16 8h1"/></>,
  chart: <><path d="M3 20h18M5 16l5-6 4 3 7-9"/></>,
  layers: <><path d="m12 3 9 5-9 5-9-5zM3 12l9 5 9-5M3 16l9 5 9-5"/></>,
  value: <><circle cx="12" cy="12" r="9"/><path d="M15 8.5c-1-1.5-6-1.5-6 1 0 3 6 1 6 4 0 2.5-5 3-6 1M12 5v14"/></>,
  forecast: <><path d="M3 19h18M4 15l5-5 4 3 8-9M16 4h5v5" strokeDasharray="3 2"/></>,
  flask: <><path d="M9 3h6M10 3v6L4 19a1 1 0 0 0 1 2h14a1 1 0 0 0 1-2L14 9V3M7 15h10"/></>,
  target: <><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/></>,
  bell: <><path d="M18 9a6 6 0 0 0-12 0c0 6-3 7-3 8h18c0-1-3-2-3-8M10 20h4"/></>,
  spark: <><path d="m12 2 2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5z"/></>,
  settings: <><circle cx="12" cy="12" r="4"/><path d="m10 3 4 0 1 3 3 1 3 3-2 3 0 3-3 2-2 3h-4l-2-3-3-1-2-3 2-3V8l3-2z"/></>,
  chevron: <path d="m9 18 6-6-6-6"/>,
  down: <path d="m6 9 6 6 6-6"/>,
  plus: <path d="M12 5v14M5 12h14"/>,
  close: <path d="M6 6l12 12M18 6 6 18"/>,
  refresh: <><path d="M20 7v5h-5M4 17v-5h5"/><path d="M5 9a8 8 0 0 1 14-2l1 5M4 12l1 5a8 8 0 0 0 14-2"/></>,
  clock: <><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></>,
  shield: <><path d="m12 3 8 3v6c0 5-4 8-8 10-4-2-8-5-8-10V6z"/><path d="m8 12 3 3 5-6"/></>,
  menu: <path d="M3 6h18M3 12h18M3 18h18"/>,
};
export function Icon({name,size=18,style}: {name: string; size?: number; style?: CSSProperties}) {
  return <svg style={style} width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name] || paths.grid}</svg>;
}
export function Mark() {
  return <svg width="37" height="37" viewBox="0 0 40 40" fill="none" aria-hidden="true">
    <path d="M4 27 15 7l7 13 5-9 10 18H26l-5-9-5 9H5z" fill="#45e3c2"/>
    <path d="m15 7 7 13-5 9-7-13z" fill="#73a8ff"/>
    <path d="m27 11 10 18H26l-5-9z" fill="#2c9bcb"/>
  </svg>;
}
