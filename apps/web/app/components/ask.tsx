// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// A yes/no question before something with wide effect, in the dashboard's own dialog:
// `const ask = useAsk()`, then `if (!(await ask({ title, body, yes }))) return;`.
import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { useI18n } from "../lib/i18n";

type Question = { title: string; body: string; yes: string };
const AskContext = createContext<(q: Question) => Promise<boolean>>(async () => false);
export const useAsk = () => useContext(AskContext);

export function AskProvider({ children }: { children: ReactNode }) {
  const { t } = useI18n();
  const dialog = useRef<HTMLDialogElement>(null);
  const [now, setNow] = useState<(Question & { done: (yes: boolean) => void }) | null>(null);
  useEffect(() => { if (now) dialog.current?.showModal(); }, [now]);
  const end = (yes: boolean) => { now?.done(yes); setNow(null); };
  return (
    <AskContext.Provider value={(q) => new Promise((done) => setNow({ ...q, done }))}>
      {children}
      {now && (
        <dialog ref={dialog} className="ask" aria-labelledby="ask-title" onCancel={() => end(false)}>
          <h2 id="ask-title" className="mid">{now.title}</h2>
          <p>{now.body}</p>
          <div className="actions-end">
            <button className="ghost" autoFocus onClick={() => end(false)}>{t.sc.controls.cancel}</button>
            <button className="danger" onClick={() => end(true)}>{now.yes}</button>
          </div>
        </dialog>)}
    </AskContext.Provider>
  );
}
