import type { ReactNode } from "react";
import type { Source, Status } from "@/lib/ask";

export type Turn = {
  key: number; question: string; text: string; sources: Source[];
  state: "searching" | "reading" | "writing" | Status | "error" | "stopped";
  id?: string; seconds?: number; model?: string; cached?: boolean; helpful?: boolean; understood?: string;
};

const LABEL: Record<Turn["state"], string> = {
  searching: "Searching 19 rules", reading: "Reading the closest paragraphs", writing: "Writing, not checked yet",
  answer: "Citations checked", ask: "Needs one detail", not_found: "Not in these rules",
  failed_check: "Could not be confirmed", error: "Something is not working", stopped: "Stopped",
};
const busy = (state: Turn["state"]) => state === "searching" || state === "reading" || state === "writing";

export function place(s: Source) {
  const paras = s.paras[0]?.includes("Introduction") || s.paras[0] === "Footnotes" ? s.paras[0] : `para ${s.paras.join(", ")}`;
  return `${s.applies_to}, ${paras}`;
}

type Props = { turn: Turn; open?: number; onOpen: (s: Source) => void; onHelpful: (yes: boolean) => void; onRetry: () => void };

export function Answer({ turn, open, onOpen, onHelpful, onRetry }: Props) {
  // "[2]" becomes a button that opens source 2
  const parts = turn.text.split(/(\[\d+(?:\s*,\s*\d+)*\])/g).flatMap<ReactNode>((part, i) => {
    if (!/^\[\d/.test(part)) return part;
    return part.match(/\d+/g)!.map((n) => {
      const source = turn.sources[Number(n) - 1];
      return source && (
        <button key={`${i}-${n}`} className="cite" aria-pressed={open === source.id} onClick={() => onOpen(source)}>
          {place(source)}
        </button>
      );
    });
  });
  const cited = turn.sources.filter((s) => s.cited);
  const others = turn.sources.filter((s) => !s.cited);
  const showOthers = turn.state === "failed_check" || turn.state === "not_found" || turn.state === "ask";

  return (
    <article className="turn">
      <h2>{turn.question}</h2>
      {turn.understood && turn.understood !== turn.question && <p className="understood">Understood as: {turn.understood}</p>}
      <p className={`status ${turn.state}`} role="status">{LABEL[turn.state]}</p>
      {turn.text && <p className={`text ${busy(turn.state) ? "draft" : ""}`}>{parts}</p>}
      {turn.state === "error" && <button className="plain" onClick={onRetry}>Try again</button>}

      {(cited.length > 0 || showOthers) && turn.sources.length > 0 && (
        <details className="sources" open={turn.state === "failed_check"}>
          <summary>{showOthers ? "Closest paragraphs found" : `${turn.sources.length} paragraphs read, ${cited.length} used`}</summary>
          <ul>
            {[...cited, ...others].map((s) => (
              <li key={s.id}>
                <button aria-pressed={open === s.id} onClick={() => onOpen(s)}>
                  <b>{s.short}</b> {place(s)}{s.cited && <span className="used">used</span>}
                </button>
              </li>
            ))}
          </ul>
        </details>
      )}

      {turn.id && (
        <footer>
          <span>{turn.cached ? "Saved answer" : `${turn.seconds?.toFixed(1)} s`} · {turn.model}</span>
          <span className="vote">
            {turn.helpful === undefined ? (
              <>Was this right? <button className="plain" onClick={() => onHelpful(true)}>Yes</button>
                <button className="plain" onClick={() => onHelpful(false)}>No</button></>
            ) : "Thanks, saved."}
          </span>
        </footer>
      )}
    </article>
  );
}
