// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// The eight agents: what each does and what it said last (GET /agents, /messages?sender=), giving
// them a job (POST /scenarios/{id}/run), and the stop switch (PUT /stop).
import { useEffect, useState } from "react";
import { api, errorText, onStopChange } from "../lib/api";
import { agentName } from "../lib/case";
import { useI18n } from "../lib/i18n";
import { isAdmin, useMe } from "../lib/me";
import { when } from "../lib/time";
import { ErrorCard } from "../components/shell";
import { Select } from "../components/select";
import { useAsk } from "../components/ask";

type Said = { text: string; at: string } | null;
type Job = { id: string; title: string; category: string; description: string; agents: string[] };

export default function AgentsPage() {
  const { lang, t } = useI18n();
  const w = t.sc.agents;
  const me = useMe();
  const ask = useAsk();
  const [agents, setAgents] = useState<{ id: string; name: string; output_schema: string; source: string }[]>([]);
  const [said, setSaid] = useState<Record<string, any>>({});
  const [jobs, setJobs] = useState<Job[]>([]);
  const [job, setJob] = useState("");
  const [running, setRunning] = useState(false);
  const [trace, setTrace] = useState<any>(null);
  const [stopped, setStopped] = useState(false);
  useEffect(() => onStopChange(setStopped), []);
  const [err, setErr] = useState("");

  const load = async () => {
    try {
      const listed = (await api.agents()).agents;
      setAgents([...listed].sort((a: any, b: any) => a.id.localeCompare(b.id)));
      const last = await Promise.all(listed.map(async (a: any) => {
        const rows = await api.messagesFrom(a.id).catch(() => []);
        return [a.id, rows.find((m: any) => m.schema === a.output_schema) ?? null];
      }));
      setSaid(Object.fromEntries(last)); setErr("");
    } catch (e) { setErr(errorText(e)); }
  };
  useEffect(() => {
    load(); setTrace(null);
    api.scenarios().then((s: Job[]) => { setJobs(s); setJob((j) => j || s[0]?.id || ""); }).catch(() => setJobs([]));
    api.stop().then((s: any) => setStopped(!!s.all)).catch(() => {});
  }, [lang]);  // eslint-disable-line react-hooks/exhaustive-deps

  const last = (id: string): Said => {
    const m = said[id];
    const say = m && w.say[m.schema];
    return say ? { text: say(m.payload?.data ?? {}, t.ov.sev, t.pj.decision, t.sc.gate), at: when(m.timestamp, lang) } : null;
  };
  const run = async () => {
    setRunning(true); setTrace(null); setErr("");
    try { setTrace(await api.runScenario(job)); await load(); } catch (e) { setErr(errorText(e)); } finally { setRunning(false); }
  };
  const toggle = async () => {
    if (!stopped && !(await ask({ title: w.stopTitle, body: t.pol.confirmStop, yes: w.stop }))) return;
    try { setStopped(!!(await api.setStop({ all: !stopped })).all); } catch (e) { setErr(errorText(e)); }
  };
  const picked = jobs.find((j) => j.id === job);
  const results = (trace?.phases ?? []).find((p: any) => p.phase === "execute")?.results ?? [];
  const everyone = [{ id: "A1", name: "", output_schema: "", source: "builtin" }, ...agents.filter((a) => a.id !== "A1")];

  return (
    <div>
      <h1 className="big">{w.title}</h1>
      <p className="lede">{w.desc}</p>
      {err && <ErrorCard label={t.common.error}>{err}</ErrorCard>}
      <div className="split">
        <div className="split-main" style={{ gap: 0 }}>
          {everyone.map((a) => {
            const s = last(a.id);
            return (
              <div key={a.id} className="agent-row">
                <span><b>{t.sc.agent[a.id] ?? a.name}</b><span className="muted">{w.job[a.id] ?? a.id}</span></span>
                <span>{s ? <><span>{s.text}</span><span className="muted">{s.at}</span></>
                  : <span className="muted">{w.never}</span>}</span>
              </div>);
          })}
        </div>
        <div className="split-side wide">
          <section className="panel">
            <h2 className="mid">{w.give}</h2>
            <p className="muted">{w.giveDesc}</p>
            <label htmlFor="job" className="sr-only">{w.job1}</label>
            <Select id="job" className="input" value={job} onChange={(e) => { setJob(e.target.value); setTrace(null); }}>
              {jobs.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
            </Select>
            {picked && (<>
              <p style={{ margin: "12px 0 0" }}>{picked.description}</p>
              <ol className="path">{["A1", ...picked.agents].map((a, i) => <li key={i}>{agentName(t, a)}</li>)}</ol>
            </>)}
            {!me?.read_only && <button onClick={run} disabled={!job || running}>{running ? w.running : w.run}</button>}
            <div aria-live="polite">
              {trace && (
                <div className="answer">
                  <b>{w.done}</b>
                  <ul className="dlog-list">{results.map((r: any, i: number) => <li key={i}>{r.headline}</li>)}</ul>
                  <a className="tap-link" href={`/workflows?id=${encodeURIComponent(trace.scenario_id)}&run=${encodeURIComponent(trace.run_id)}`}>{w.open}</a>
                </div>)}
            </div>
          </section>
          <section className="panel">
            <h2 className="mid">{w.stopTitle}</h2>
            <p className="muted">{stopped ? w.stopped : w.stopDesc}</p>
            {isAdmin(me) && <button className={stopped ? "" : "danger"} onClick={toggle} aria-pressed={stopped}>{stopped ? w.resume : w.stop}</button>}
          </section>
        </div>
      </div>
      <nav className="more-links"><a href="/scenarios">{w.all}</a><a href="/kpi">{w.kpi}</a></nav>
    </div>
  );
}
