"use client";
import { useEffect, useRef, useState } from "react";

type Paragraph = {
  title: string; applies_to: string; chapter: string; heading: string; paras: string[]; source_url: string;
  parts: { id: number; text: string; used: boolean }[];
};

/** The real RBI paragraph, with the passage that the model read marked. */
export function Rule({ id, onClose }: { id: number; onClose: () => void }) {
  const [rule, setRule] = useState<Paragraph | "loading" | "error">("loading");
  const box = useRef<HTMLElement>(null);

  useEffect(() => {
    let current = true; // a slow answer for an old click must not replace a newer one
    setRule("loading");
    fetch(`/api/paragraph/${id}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((r) => current && setRule(r), () => current && setRule("error"));
    return () => { current = false; };
  }, [id]);

  useEffect(() => {
    if (typeof rule === "string") return;
    box.current?.querySelector("mark")?.scrollIntoView({ block: "center" });
  }, [rule]);

  useEffect(() => {
    const close = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [onClose]);

  return (
    <aside className="rule" ref={box} aria-label="Rule text">
      <button className="plain close" onClick={onClose}>Close</button>
      {rule === "loading" && <p className="muted">Opening the rule</p>}
      {rule === "error" && <p className="muted">This paragraph could not be opened. Close it and try again.</p>}
      {typeof rule !== "string" && (
        <>
          <p className="for">{rule.applies_to}</p>
          <h3>{rule.title}</h3>
          <p className="where">{[rule.chapter, rule.heading].filter(Boolean).join(" / ")}</p>
          <div className="paper">
            <span className="number">{rule.paras.join(", ")}</span>
            <div>
              {rule.parts.map((p) => {
                const lines = p.text.split("\n").map((line, i) => <span className="line" key={i}>{line}</span>);
                return p.used ? <mark key={p.id}>{lines}</mark> : <div key={p.id}>{lines}</div>;
              })}
            </div>
          </div>
          <a href={rule.source_url} target="_blank" rel="noreferrer">Read the full rule on rbi.org.in</a>
        </>
      )}
    </aside>
  );
}
