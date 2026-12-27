// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// A date field: type YYYY-MM-DD, or pick a day from the calendar. The value is "" or a real date.
import { useEffect, useRef, useState } from "react";
import { useI18n } from "../lib/i18n";
import { dateLocale } from "../lib/time";
import { usePopover } from "./popover";

const iso = (y: number, m: number, d: number) => new Date(Date.UTC(y, m, d)).toISOString().slice(0, 10);
const real = (s: string) => /^\d{4}-\d{2}-\d{2}$/.test(s) && !Number.isNaN(Date.parse(s)) && new Date(s).toISOString().startsWith(s);

export function DateInput({ value, onChange, id, disabled }: {
  value: string; onChange: (value: string) => void; id?: string; disabled?: boolean }) {
  const { lang, t } = useI18n();
  const c = t.sc.controls;
  const anchor = useRef<HTMLSpanElement>(null);
  const box = useRef<HTMLDivElement>(null);
  const [text, setText] = useState(value);
  const [open, setOpen] = useState(false);
  const [month, setMonth] = useState<[number, number]>([2026, 0]);
  useEffect(() => setText(value), [value]);
  usePopover(open, anchor, box, () => setOpen(false));

  const show = () => {
    const from = real(value) ? new Date(value) : new Date();
    setMonth([from.getUTCFullYear(), from.getUTCMonth()]); setOpen(true);
  };
  const step = (n: number) => setMonth(([y, m]) => { const d = new Date(Date.UTC(y, m + n, 1)); return [d.getUTCFullYear(), d.getUTCMonth()]; });
  const type = (v: string) => { setText(v); if (v === "" || real(v)) onChange(v); };
  const [y, m] = month;
  const lead = new Date(Date.UTC(y, m, 1)).getUTCDay();
  const days = new Date(Date.UTC(y, m + 1, 0)).getUTCDate();
  const fmt = (o: Intl.DateTimeFormatOptions, d: Date) => new Intl.DateTimeFormat(dateLocale(lang), { ...o, timeZone: "UTC" }).format(d);
  return (
    <span className="date" ref={anchor}>
      <input id={id} className="input" inputMode="numeric" placeholder="YYYY-MM-DD" value={text} disabled={disabled} maxLength={10}
        onChange={(e) => type(e.target.value)} onBlur={() => !real(text) && text !== value && setText(value)} />
      <button type="button" className="ghost icon-btn" aria-label={c.calendar} aria-expanded={open} disabled={disabled}
        onClick={(e) => { e.preventDefault(); if (open) setOpen(false); else show(); }}>
        <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true"><path d="M2.5 4.5h11v9h-11zM2.5 7.5h11M5.5 2.5v3M10.5 2.5v3" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" strokeLinecap="round" /></svg>
      </button>
      <div ref={box} popover="manual" className="pop calendar" role="dialog" aria-label={c.calendar}
        onClick={(e) => e.preventDefault()} onKeyDown={(e) => { if (e.key === "Escape") { e.stopPropagation(); setOpen(false); } }}>
        {open && (<>
          <div className="cal-head">
            <button type="button" className="ghost icon-btn" aria-label={c.prev} onClick={() => step(-1)}>‹</button>
            <b aria-live="polite">{fmt({ year: "numeric", month: "long" }, new Date(Date.UTC(y, m, 1)))}</b>
            <button type="button" className="ghost icon-btn" aria-label={c.next} onClick={() => step(1)}>›</button>
          </div>
          <div className="cal-grid">
            {/* 1 January 2023 was a Sunday */}
            {[0, 1, 2, 3, 4, 5, 6].map((d) => <span key={d} className="cal-wd">{fmt({ weekday: "narrow" }, new Date(Date.UTC(2023, 0, 1 + d)))}</span>)}
            {Array.from({ length: lead }, (_, i) => <span key={`_${i}`} />)}
            {Array.from({ length: days }, (_, i) => {
              const d = iso(y, m, i + 1);
              return <button key={d} type="button" className={d === value ? "on" : ""} aria-pressed={d === value}
                aria-label={fmt({ dateStyle: "long" }, new Date(d))} onClick={() => { onChange(d); setOpen(false); }}>{i + 1}</button>;
            })}
          </div>
          {value && <button type="button" className="link-btn" onClick={() => { onChange(""); setOpen(false); }}>{c.clear}</button>}
        </>)}
      </div>
    </span>
  );
}
