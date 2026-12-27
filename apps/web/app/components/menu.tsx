// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// A button that opens a short list of actions, for what would otherwise be a row of buttons.
import { useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import { useI18n } from "../lib/i18n";
import { Icon } from "./icons";
import { usePopover } from "./popover";

export function Menu({ label, items, primary }: { label: ReactNode; items: { label: string; run: () => void }[]; primary?: boolean }) {
  const button = useRef<HTMLButtonElement>(null);
  const box = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState(false);
  usePopover(open, button, box, () => setOpen(false), true);
  const focus = (i: number) => (box.current?.children[(i + items.length) % items.length] as HTMLElement | undefined)?.focus();
  const onKey = (e: KeyboardEvent) => {
    const at = [...(box.current?.children ?? [])].indexOf(document.activeElement as Element);
    if (e.key === "ArrowDown") { e.preventDefault(); focus(at + 1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); focus(at < 0 ? -1 : at - 1); }
    else if (e.key === "Escape") { e.stopPropagation(); setOpen(false); button.current?.focus(); }
    else if (e.key === "Tab") setOpen(false);
  };
  return (
    <span onKeyDown={onKey}>
      <button ref={button} type="button" className={primary ? "select" : "ghost select"} aria-haspopup="menu" aria-expanded={open} onClick={() => setOpen(!open)}>
        <span className="row" style={{ gap: 6 }}>{label}</span>
        <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M4 6.5l4 4 4-4" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" /></svg>
      </button>
      <div ref={box} role="menu" popover="manual" className="pop menu-list">
        {open && items.map((x) => (
          <button key={x.label} type="button" role="menuitem" onClick={() => { setOpen(false); x.run(); }}>{x.label}</button>))}
      </div>
    </span>
  );
}

// Reads the page's data again. An icon: the pages already load themselves when opened.
export function Refresh({ onClick, disabled }: { onClick: () => void; disabled?: boolean }) {
  const { t } = useI18n();
  return (
    <button className="ghost icon-btn" aria-label={t.common2.refresh} title={t.common2.refresh} disabled={disabled} onClick={onClick}>
      <Icon.refresh />
    </button>
  );
}
