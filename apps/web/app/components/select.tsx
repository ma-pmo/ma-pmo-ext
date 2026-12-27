// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// A dropdown that looks the same in every browser. Used like <select>: <option> children, and
// onChange gets { target: { value } }. Arrow keys, Home, End, typing a letter, Enter and Escape
// work as in a native one; screen readers hear a combobox with a list.
import { Children, isValidElement, useId, useRef, useState, type CSSProperties, type KeyboardEvent, type ReactElement,
  type ReactNode } from "react";
import { usePopover } from "./popover";

type OptionProps = { value?: string | number; children?: ReactNode };
type Props = {
  value: string | number; onChange: (e: { target: { value: string } }) => void; children: ReactNode;
  id?: string; className?: string; style?: CSSProperties; disabled?: boolean; "aria-label"?: string;
};
const words = (n: ReactNode): string => Children.toArray(n).filter((x) => typeof x !== "object").join("");

export function Select({ value, onChange, children, id, className = "input", style, disabled, "aria-label": label }: Props) {
  const list = useId();
  const button = useRef<HTMLButtonElement>(null);
  const box = useRef<HTMLDivElement>(null);
  const typed = useRef({ text: "", at: 0 });
  const [open, setOpen] = useState(false);
  const [at, setAt] = useState(0);
  const options = Children.toArray(children)
    .filter((c): c is ReactElement<OptionProps> => isValidElement(c))
    .map((c) => ({ value: String(c.props.value ?? words(c.props.children)), text: words(c.props.children) }));
  const chosen = options.findIndex((o) => o.value === String(value));
  usePopover(open, button, box, () => setOpen(false), true);

  const move = (i: number) => {
    const next = Math.max(0, Math.min(options.length - 1, i));
    setAt(next);
    box.current?.children[next]?.scrollIntoView({ block: "nearest" });
  };
  const show = () => { setAt(Math.max(0, chosen)); setOpen(true); };
  const pick = (i: number) => {
    setOpen(false);
    if (options[i] && i !== chosen) onChange({ target: { value: options[i].value } });
  };
  const onKey = (e: KeyboardEvent) => {
    const jump: Record<string, number> = { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: options.length - 1 };
    if (e.key in jump) { e.preventDefault(); if (open) move(jump[e.key]); else show(); }
    else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); if (open) pick(at); else show(); }
    else if (e.key === "Escape" && open) { e.preventDefault(); e.stopPropagation(); setOpen(false); }
    else if (e.key === "Tab") setOpen(false);
    else if (e.key.length === 1 && !e.metaKey && !e.ctrlKey && !e.altKey) {
      const now = Date.now();
      typed.current = { text: (now - typed.current.at < 700 ? typed.current.text : "") + e.key.toLowerCase(), at: now };
      const i = options.findIndex((o) => o.text.toLowerCase().startsWith(typed.current.text));
      if (i >= 0) { if (!open) show(); move(i); }
    }
  };
  return (<>
    <button ref={button} type="button" id={id} role="combobox" aria-haspopup="listbox" aria-expanded={open} aria-controls={list}
      aria-label={label} aria-activedescendant={open ? `${list}-${at}` : undefined} disabled={disabled}
      className={`${className} select`} style={style} onClick={() => (open ? setOpen(false) : show())} onKeyDown={onKey}
      onBlur={() => setOpen(false)}>
      <span>{options[chosen]?.text ?? ""}</span>
      <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M4 6.5l4 4 4-4" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" /></svg>
    </button>
    {/* inside a <label>, a click here must not press the button again; keep the focus on the button */}
    <div ref={box} id={list} role="listbox" popover="manual" className="pop select-list"
      onClick={(e) => e.preventDefault()} onMouseDown={(e) => e.preventDefault()}>
      {open && options.map((o, i) => (
        <div key={o.value} id={`${list}-${i}`} role="option" aria-selected={i === chosen} className={i === at ? "at" : ""}
          onPointerMove={() => i !== at && setAt(i)} onClick={() => pick(i)}>
          <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">{i === chosen && <path d="M3 8.5l3.2 3.2L13 5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />}</svg>
          <span>{o.text}</span>
        </div>))}
    </div>
  </>);
}
