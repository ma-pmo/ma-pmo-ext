// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// A box that opens under a control, in the browser's top layer (popover), so no table or card
// cuts it off. It flips up when there is no room below and closes when the page moves.
import { useEffect, useLayoutEffect, type RefObject } from "react";

export function usePopover(open: boolean, anchor: RefObject<HTMLElement | null>, box: RefObject<HTMLElement | null>,
  close: () => void, matchWidth = false) {
  useLayoutEffect(() => {
    const a = anchor.current, b = box.current;
    if (!a || !b) return;
    const showing = b.matches(":popover-open");
    if (!open) { if (showing) b.hidePopover(); return; }
    if (!showing) b.showPopover();
    const r = a.getBoundingClientRect();
    if (matchWidth) b.style.minWidth = `${r.width}px`;
    b.style.maxWidth = `${window.innerWidth - 16}px`;
    const below = window.innerHeight - r.bottom - 12, above = r.top - 12;
    const up = below < Math.min(b.scrollHeight, 240) && above > below;
    b.style.maxHeight = `${Math.max(120, Math.min(360, up ? above : below))}px`;
    b.style.top = up ? `${r.top - b.offsetHeight - 4}px` : `${r.bottom + 4}px`;
    b.style.left = `${Math.max(8, Math.min(r.left, window.innerWidth - b.offsetWidth - 8))}px`;
  });
  useEffect(() => {
    if (!open) return;
    // a scroll that ended before the click can still report late: close only if the control moved
    const from = anchor.current?.getBoundingClientRect();
    const moved = () => {
      const now = anchor.current?.getBoundingClientRect();
      if (!from || !now || Math.abs(now.top - from.top) + Math.abs(now.left - from.left) > 2) close();
    };
    const outside = (e: PointerEvent) => {
      const at = e.target as Node;
      if (!box.current?.contains(at) && !anchor.current?.contains(at)) close();
    };
    window.addEventListener("scroll", moved, true);
    window.addEventListener("resize", close);
    document.addEventListener("pointerdown", outside);
    return () => {
      window.removeEventListener("scroll", moved, true);
      window.removeEventListener("resize", close);
      document.removeEventListener("pointerdown", outside);
    };
  });  // `close` is a new function on every render
}
