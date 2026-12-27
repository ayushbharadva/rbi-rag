"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { Answer, type Turn } from "@/components/Answer";
import { Rule } from "@/components/Rule";
import { ask, type Message } from "@/lib/ask";

const EXAMPLES = [
  { q: "Up to what amount can an NBFC close a reported fraud case for statistical purposes?", why: "Banks have a different limit" },
  { q: "My UPI transfer failed but the money left my account. By when must it be reversed?", why: "The answer is inside a table" },
  { q: "Do we need RBI approval to start issuing credit cards?", why: "Depends on who is asking" },
  { q: "What is the current RBI repo rate?", why: "Not in these rules" },
];

export default function Page() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [draft, setDraft] = useState("");
  const [openId, setOpenId] = useState<number>();
  const running = useRef<AbortController>(null);
  const end = useRef<HTMLDivElement>(null);
  const last = turns.at(-1);
  const busy = !!last && ["searching", "reading", "writing"].includes(last.state);

  const change = useCallback((key: number, update: Partial<Turn> | ((t: Turn) => Partial<Turn>)) => {
    setTurns((all) => all.map((t) => (t.key === key ? { ...t, ...(typeof update === "function" ? update(t) : update) } : t)));
  }, []);

  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [turns.length, last?.state]);

  async function send(question: string, before: Turn[] = turns) {
    question = question.trim();
    if (question.length < 3 || busy) return;
    const key = Date.now();
    const started = performance.now();
    const history: Message[] = before.filter((t) => ["answer", "ask", "not_found"].includes(t.state)).slice(-2)
      .flatMap((t) => [{ role: "user", content: t.understood ?? t.question }, { role: "assistant", content: t.text }]);
    setTurns([...before, { key, question, text: "", sources: [], state: "searching" }]);
    setDraft("");
    const control = (running.current = new AbortController());
    try {
      await ask(question, history, {
        sources: (sources) => change(key, { sources, state: "reading" }),
        token: (t) => change(key, (turn) => ({ text: turn.text + t, state: "writing" })),
        done: (d) => change(key, {
          state: d.status, text: d.text, sources: d.sources, id: d.id, model: d.model, cached: d.cached,
          understood: d.question, seconds: (performance.now() - started) / 1000,
        }),
      }, control.signal);
    } catch (e) {
      if (control.signal.aborted) change(key, { state: "stopped", text: "" });
      else change(key, { state: "error", text: e instanceof TypeError ? "The server cannot be reached." : (e as Error).message });
    }
  }

  function vote(turn: Turn, helpful: boolean) {
    change(turn.key, { helpful });
    fetch("/api/feedback", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id: turn.id, helpful }),
    }).then((r) => { if (!r.ok) throw new Error(); }).catch(() => change(turn.key, { helpful: undefined }));
  }

  return (
    <div className={`page ${openId ? "with-rule" : ""}`}>
      <main>
        <header>
          <h1>RBI Rulebook</h1>
          {turns.length > 0 && !busy && <button className="plain" onClick={() => { setTurns([]); setOpenId(undefined); }}>New conversation</button>}
        </header>

        {turns.length === 0 && (
          <section className="start">
            <p className="lead">Ask about KYC, cards, fraud, outsourcing or digital payments. Every answer shows the RBI paragraph it came from.</p>
            <ul>
              {EXAMPLES.map(({ q, why }) => (
                <li key={q}><button onClick={() => send(q)}>{q}<span>{why}</span></button></li>
              ))}
            </ul>
          </section>
        )}

        {turns.map((turn, i) => (
          <Answer key={turn.key} turn={turn} open={openId} onOpen={(s) => setOpenId(s.id)}
            onHelpful={(yes) => vote(turn, yes)} onRetry={() => send(turn.question, turns.slice(0, i))} />
        ))}
        <div ref={end} className="end" />

        <form onSubmit={(e) => { e.preventDefault(); send(draft); }}>
          <label htmlFor="question">Your question</label>
          <div>
            <input id="question" value={draft} maxLength={500} autoComplete="off" autoFocus
              placeholder={turns.length ? "Ask a follow-up, e.g. And for NBFCs?" : "How often must an NBFC update KYC?"}
              onChange={(e) => setDraft(e.target.value)} />
            {busy
              ? <button type="button" onClick={() => running.current?.abort()}>Stop</button>
              : <button type="submit" disabled={draft.trim().length < 3}>Ask</button>}
          </div>
          <small>Covers 19 RBI rules as saved on 27 December 2026. Not legal advice.</small>
        </form>
      </main>
      {openId && <Rule id={openId} onClose={() => setOpenId(undefined)} />}
    </div>
  );
}
