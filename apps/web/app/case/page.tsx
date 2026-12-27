// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// One case (GET /cases): what the agents found, where they disagree, more to ask them, and one
// decision that settles the project's questions. Each question is answered through
// POST /approvals/{id} with close_repeats, so every approval rule applies to it.
import { Suspense, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api, errorText, problemsOf } from "../lib/api";
import { agentName, caseHref, caseTitle, findingText, gateName, inWords, questionText, type Case, type Cases, type Question,
  type Voice } from "../lib/case";
import { useI18n } from "../lib/i18n";
import { LOCAL_APPROVER, useMe } from "../lib/me";
import { usePlace } from "../lib/place";
import { AssessmentPanel } from "../components/assessment";
import { ReviewDetail } from "../components/review";
import { ErrorCard } from "../components/shell";
import { DateInput } from "../components/date-input";

type Choice = "approve" | "reject" | "wait";
type Outcome = { q: Question; result: "approve" | "reject" | "second" | "error"; detail?: string; settled: number;
  record?: string; todos: number };
const CHOICES: Choice[] = ["approve", "reject", "wait"];

// What "go ahead" and "stop and replan" mean for each kind of question. Stopping refuses the gate
// and the schedule, but keeps the risk agent's mitigation: refusing that would dismiss the warning.
function preset(q: Question, go: boolean): Choice {
  if (q.kind === "risk") return "approve";
  if (["gate", "schedule", "allocation"].includes(q.kind)) return go ? "approve" : "reject";
  return "wait";
}

function Side({ title, voices, tone }: { title: string; voices: Voice[]; tone: string }) {
  const { t } = useI18n();
  const k = t.sc.case;
  return (
    <div className={`side ${tone}`}>
      <h3>{title}</h3>
      {voices.map((v, i) => (
        <div key={i} className="voice">
          <b>{agentName(t, v.agent)}</b>
          <p>{v.decision ? k.decision[v.decision] ?? v.decision
            : v.severity ? k.againstRisk(t.ov.sev[v.severity] ?? v.severity, v.probability ?? null) : k.objection[v.constraint ?? ""] ?? inWords(t, v.rationale ?? "")}</p>
          {!!v.conditions?.length && <p className="muted">{k.condition(v.conditions)}</p>}
        </div>))}
    </div>
  );
}

function AskAgents({ c }: { c: Case }) {
  const { t } = useI18n();
  const k = t.sc.case;
  const { portfolio: scope } = usePlace();
  const [on, setOn] = useState("");
  const [answer, setAnswer] = useState<{ who: string; lines: string[] } | null>(null);
  const waits = c.findings.find((f) => f.kind === "schedule")?.waiting_tasks?.[0];
  const task: string | undefined = waits?.for?.[0];
  const ask = async (what: "whatif" | "past") => {
    setOn(what); setAnswer(null);
    try {
      if (what === "whatif") {
        const r = await api.whatIf(c.project_id!, task!, 5, scope);
        setAnswer({ who: agentName(t, "A2"), lines: [
          t.pj.result(r.task_id, r.delay_days, r.project_delay_days, r.finish_after, r.past_deadline_days)] });
      } else {
        const found = (await api.knowledgeSearch(waits ? "dependency blocked delay" : "schedule delay risk")).citations ?? [];
        setAnswer({ who: agentName(t, "A7"), lines: found.length
          ? found.slice(0, 2).map((x: any) => `${x.project_ref}: ${x.excerpt}`) : [k.noPast] });
      }
    } catch (e) { setAnswer({ who: "", lines: [problemsOf(e).join(" ")] }); }
  };
  return (
    <section>
      <h2 className="mid">{k.askTitle}</h2>
      <div className="row">
        {c.project_id && task && (
          <button className="ghost" aria-pressed={on === "whatif"} onClick={() => ask("whatif")}>{k.askWhatIf(task)}</button>)}
        <button className="ghost" aria-pressed={on === "past"} onClick={() => ask("past")}>{k.askPast}</button>
      </div>
      <div aria-live="polite">
        {on && !answer && <p className="muted">{k.asking}</p>}
        {answer && <div className="answer"><b>{answer.who}</b>{answer.lines.map((l, i) => <p key={i}>{l}</p>)}</div>}
      </div>
    </section>
  );
}

function QuestionRow({ q, choice, onChoose, locked }: {
  q: Question; choice?: Choice; onChoose: (c: Choice) => void; locked: boolean }) {
  const { t } = useI18n();
  const k = t.sc.case;
  const [open, setOpen] = useState(false);
  const d = q.payload.data ?? {};
  const two = q.two_people;
  const facts = [d.signal, d.mitigation, d.rationale, d.executive_summary,
    ...(d.checklist ?? []).map((x: any) => `${x.passed ? "✓" : "✕"} ${x.criterion}${x.note ? ` (${x.note})` : ""}`)].filter(Boolean);
  return (
    <li className="q">
      <b>{questionText(t, q)}</b>
      {q.repeats > 0 && <span className="muted">{k.repeats(q.repeats)}</span>}
      {q.signoffs.length > 0 ? <span className="warn small">{k.signed(q.signoffs.map((s) => s.who).join(t.common2.comma))}</span>
        : two && <span className="muted">{k.two}</span>}
      {q.paused_run && <span className="warn small">{k.paused}</span>}
      <div className="q-foot">
        <div className="seg" role="group" aria-label={questionText(t, q)}>
          {CHOICES.map((c) => (
            <button key={c} type="button" disabled={locked} aria-pressed={(choice ?? "wait") === c}
              className={(choice ?? "wait") === c ? `on ${c}` : ""} onClick={() => onChoose(c)}>{k[c]}</button>))}
        </div>
        <button type="button" className="link-btn" aria-expanded={open} onClick={() => setOpen(!open)}>
          {open ? k.closeDetails : k.details}</button>
      </div>
      {open && (
        <div className="q-more">
          {facts.length > 0 && <ul className="dlog-list">{facts.map((x: string, i: number) => <li key={i}>{x}</li>)}</ul>}
          {q.review && <ReviewDetail review={q.review} />}
          {q.decision_id && <AssessmentPanel id={q.decision_id} />}
        </div>)}
    </li>
  );
}

function Decide({ c, onDone }: { c: Case; onDone: (o: Outcome[]) => void }) {
  const { t } = useI18n();
  const k = t.sc.case;
  const me = useMe();
  const [pick, setPick] = useState<Record<number, Choice>>({});
  const [who, setWho] = useState(LOCAL_APPROVER);
  const [why, setWhy] = useState("");
  const [todo, setTodo] = useState({ text: "", debtor: "", due: "" });
  const [busy, setBusy] = useState(false);
  const [each, setEach] = useState(false);
  const [err, setErr] = useState("");

  const chosen = c.questions.filter((q) => (pick[q.approval_id] ?? "wait") !== "wait");
  const approving = chosen.filter((q) => pick[q.approval_id] === "approve");
  const rejecting = chosen.length > approving.length;
  const challenged = approving.some((q) => q.needs_reason);
  const needsWhy = rejecting || challenged;
  const gates = approving.filter((q) => q.kind === "gate");
  const conditions = gates.reduce((n, q) => n + (q.payload.data.decision === "conditional" ? (q.payload.data.conditions ?? []).length : 0), 0);
  // the first of two approvals is recorded, but settles nothing yet
  const firstOfTwo = (q: Question) => q.two_people && !q.signoffs.length && pick[q.approval_id] === "approve";
  const settles = chosen.reduce((n, q) => n + (firstOfTwo(q) ? 0 : 1 + q.repeats), 0);
  const can = c.questions.some((q) => ["gate", "schedule", "allocation"].includes(q.kind));
  const matches = (go: boolean) => c.questions.every((q) => (pick[q.approval_id] ?? "wait") === preset(q, go));
  const conditional = c.questions.some((q) => q.kind === "gate" && q.payload.data.decision === "conditional");
  const readOnly = !!me?.read_only;
  const people = [...new Set(c.questions.flatMap((q) => q.accountable))];

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (needsWhy && !why.trim()) {
      setErr(rejecting ? k.whyReject : k.whyChallenged);
      document.getElementById("why")?.focus();
      return;
    }
    setBusy(true); setErr("");
    const out: Outcome[] = [];
    // the follow-up belongs to one approval, so it becomes one to-do
    let extra = todo.text.trim() ? [{ text: todo.text.trim(), debtor: todo.debtor.trim() || undefined, due: todo.due || undefined }] : undefined;
    for (const q of chosen) {
      const decision = pick[q.approval_id] as "approve" | "reject";
      try {
        const r = await api.answerCase(q.approval_id, { approver: who.trim() || LOCAL_APPROVER, decision,
          rationale: why.trim() || undefined, conditions: decision === "approve" ? extra : undefined });
        const second = r.decision === "pending";
        if (decision === "approve" && !second) extra = undefined;
        out.push({ q, result: second ? "second" : decision, settled: second ? 0 : 1 + (r.closed_repeats ?? []).length,
          record: r.decision_record, todos: (r.commitments ?? []).length });
      } catch (e2) { out.push({ q, result: "error", detail: problemsOf(e2).join(" "), settled: 0, todos: 0 }); }
    }
    setBusy(false);
    onDone(out);
  };

  return (
    <form className="decide" onSubmit={submit}>
      <h2 className="mid">{k.mine}</h2>
      {can && (
        <div className="options">
          {[true, false].map((go) => (
            <button key={String(go)} type="button" className={`option${matches(go) ? " on" : ""}`} aria-pressed={matches(go)}
              onClick={() => setPick(Object.fromEntries(c.questions.map((q) => [q.approval_id, preset(q, go)])))}>
              {go ? (conditional ? k.goIf : k.go) : k.stop}</button>))}
        </div>)}
      <div className="how">
        <h3 className="small-head">{k.how}</h3>
        {can && <button type="button" className="link-btn" aria-expanded={each} onClick={() => setEach(!each)}>{each ? k.eachClose : k.each}</button>}
      </div>
      {each || !can ? (
        <ul className="plain">
          {c.questions.map((q) => <QuestionRow key={q.approval_id} q={q} choice={pick[q.approval_id]} locked={busy}
            onChoose={(v) => setPick((p) => ({ ...p, [q.approval_id]: v }))} />)}
        </ul>
      ) : (
        <ul className="plain">
          {c.questions.map((q) => {
            const v = pick[q.approval_id];
            return (
              <li key={q.approval_id} className="q-line"><span>{questionText(t, q)}
                {q.signoffs.length > 0 && <span className="warn small block">{k.signed(q.signoffs.map((s) => s.who).join(t.common2.comma))}</span>}</span>
                <b className={v === "approve" ? "good" : v === "reject" ? "bad" : "muted"}>{v ? k[v] : "–"}</b></li>);
          })}
        </ul>)}
      {approving.some(firstOfTwo) && <p className="muted">{approving.filter(firstOfTwo).map((q) => questionText(t, q)).join(t.common2.comma)}: {k.two}</p>}
      {people.length > 0 && <p className="muted wrap-any">{k.accountable(people.join(t.common2.comma))}</p>}
      {conditions > 0 && <p className="muted">{k.auto(conditions)}</p>}
      <label htmlFor="todo">{k.todo}</label>
      <input id="todo" className="input" placeholder={k.todoHint} value={todo.text} disabled={approving.length === 0}
        onChange={(e) => setTodo({ ...todo, text: e.target.value })} aria-describedby="todo-help" />
      {approving.length === 0 && chosen.length > 0 && <p id="todo-help" className="muted">{k.todoOnly}</p>}
      {todo.text && approving.length > 0 && (
        <div className="two">
          <div><label htmlFor="who">{k.who}</label>
            <input id="who" className="input" value={todo.debtor} onChange={(e) => setTodo({ ...todo, debtor: e.target.value })} /></div>
          <div><label htmlFor="due">{k.due}</label>
            <DateInput id="due" value={todo.due} onChange={(v) => setTodo({ ...todo, due: v })} /></div>
        </div>)}
      <label htmlFor="why">{needsWhy ? k.whyNeeded : k.why}</label>
      <textarea id="why" className="input" rows={2} value={why} onChange={(e) => setWhy(e.target.value)} aria-describedby="why-help" />
      <p id="why-help" className="muted">{rejecting ? k.whyReject : challenged ? k.whyChallenged : ""}</p>
      {me && !me.auth_enabled && !readOnly && (<>
        <label htmlFor="as">{k.as}</label>
        <input id="as" className="input" value={who} onChange={(e) => setWho(e.target.value)} />
      </>)}
      {readOnly ? <p className="muted">{k.readOnly}</p>
        : <button className="wide" disabled={busy || chosen.length === 0}>{busy ? k.sending : chosen.length && !settles ? k.sign : k.submit(settles)}</button>}
      <p role="alert" className="bad">{err}</p>
    </form>
  );
}

function Done({ outcomes, left, next, onStay }: { outcomes: Outcome[]; left: number; next: Case | null; onStay: () => void }) {
  const { t } = useI18n();
  const k = t.sc.case;
  const settled = outcomes.reduce((n, o) => n + o.settled, 0);
  const todos = outcomes.reduce((n, o) => n + o.todos, 0);
  return (
    <div className="decide done" role="status">
      <h2 className="mid">{settled ? k.doneTitle : k.mine}</h2>
      {settled > 0 && <p>{k.settled(settled)}{todos > 0 && ` ${k.todosMade(todos)}`}</p>}
      <ul className="plain qs">
        {outcomes.map((o) => (
          <li key={o.q.approval_id} className="q">
            <b>{questionText(t, o.q)}</b>
            <span className={o.result === "error" ? "bad small" : o.result === "second" ? "warn small" : "muted"}>
              {k.r[o.result]}{o.detail ? `: ${o.detail}` : ""}</span>
            {o.record && <a className="tap-link" href={`/decisions?id=${encodeURIComponent(o.record)}`}>{k.record}</a>}
          </li>))}
      </ul>
      {left > 0 && <p>{k.left(left)}</p>}
      <div className="row">
        <a className="btn" href={next ? caseHref(next) : "/"}>{next ? k.next : k.home}</a>
        {left > 0 && <button className="ghost" onClick={onStay}>{k.review}</button>}
      </div>
    </div>
  );
}

function CaseView() {
  const project = useSearchParams().get("project");
  const { lang, t } = useI18n();
  const k = t.sc.case;
  const { portfolio: scope } = usePlace();
  const [data, setData] = useState<Cases | null>(null);
  const [shown, setShown] = useState<Case | null>(null);  // kept on screen after its last question is answered
  const [done, setDone] = useState<Outcome[] | null>(null);
  const [round, setRound] = useState(0);
  const [err, setErr] = useState("");

  const load = useCallback(async () => {
    try {
      const got: Cases = await api.cases(scope);
      const mine = got.cases.find((c) => c.project_id === project) ?? null;
      setData(got); setErr("");
      if (mine) setShown(mine);
      return mine;
    } catch (e) { setErr(errorText(e)); return null; }
  }, [scope, project]);
  useEffect(() => { setDone(null); setShown(null); load(); }, [load, lang]);

  if (err) return <ErrorCard label={t.common.apiError}>{err}</ErrorCard>;
  if (!data) return <p className="muted">{t.sc.loading}</p>;
  if (!shown) return <p className="lede">{k.gone}</p>;
  const now = data.cases.find((c) => c.project_id === project);
  const next = data.cases.find((c) => c.project_id !== project) ?? null;
  const c = shown;
  return (
    <div>
      <h1 className="big">{caseTitle(t, c)}</h1>
      <p className="lede">{k.sub(c.project_id ?? t.sc.today.portfolio, c.waiting, c.questions.length)}
        {c.project_id && <>{" "}<a href={`/projects?id=${encodeURIComponent(c.project_id)}`}>{t.pj.openProject}</a></>}</p>
      <div className="split">
        <div className="split-main">
          <section>
            <h2 className="mid">{k.found}</h2>
            <ul className="plain">
              {c.findings.map((f, i) => (
                <li key={i} className="finding">
                  <b>{agentName(t, f.agent)}</b>
                  <span><span>{findingText(t, f)}</span><span className="muted">{k.source}: {k.src[f.kind] ?? f.kind}</span></span>
                </li>))}
            </ul>
          </section>
          {c.split && (
            <section>
              <h2 className="mid">{k.splitTitle(gateName(t, c.split.gate))}</h2>
              <div className="sides">
                <Side title={k.for} voices={c.split.for} tone="yes" />
                <Side title={k.against} voices={c.split.against} tone="no" />
              </div>
            </section>)}
          <AskAgents c={c} />
        </div>
        <div className="split-side wide">
          {done ? <Done outcomes={done} left={now?.waiting ?? 0} next={next} onStay={() => { setDone(null); setRound((n) => n + 1); }} />
            : <Decide key={round} c={c} onDone={async (o) => { await load(); setDone(o); window.scrollTo({ top: 0 }); }} />}
        </div>
      </div>
    </div>
  );
}

export default function CasePage() {
  return <Suspense><CaseView /></Suspense>;
}
