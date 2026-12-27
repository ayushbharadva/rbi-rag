export type Source = {
  id: number; short: string; applies_to: string; chapter: string; heading: string;
  paras: string[]; text: string; source_url: string; cited: boolean;
};
export type Status = "answer" | "ask" | "not_found" | "failed_check";
export type Done = {
  id: string; status: Status; text: string; question: string; sources: Source[];
  ms: Record<string, number>; model: string; cached: boolean;
};
export type Message = { role: "user" | "assistant"; content: string };
type Handlers = { sources: (s: Source[]) => void; token: (t: string) => void; done: (d: Done) => void };

/** Sends a question and calls the handlers as events arrive. Throws a message that can be shown to people. */
export async function ask(question: string, history: Message[], on: Handlers, signal: AbortSignal) {
  const response = await fetch("/api/ask", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, history }), signal,
  });
  if (!response.ok || !response.body) {
    const detail = (await response.json().catch(() => null))?.detail;
    throw new Error(typeof detail === "string" ? detail : "The server did not answer. Is the API running?");
  }
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  let finished = false;
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    // A network packet can end in the middle of an event, so only handle complete ones.
    for (let end = buffer.indexOf("\n\n"); end >= 0; end = buffer.indexOf("\n\n")) {
      const [first, second] = buffer.slice(0, end).split("\n");
      buffer = buffer.slice(end + 2);
      const kind = first.replace("event: ", "");
      const data = JSON.parse(second.replace("data: ", ""));
      if (kind === "error") throw new Error(data);
      if (kind === "sources") on.sources(data);
      if (kind === "token") on.token(data);
      if (kind === "done") { finished = true; on.done(data); }
    }
  }
  if (!finished) throw new Error("The connection stopped before the answer was complete.");
}
