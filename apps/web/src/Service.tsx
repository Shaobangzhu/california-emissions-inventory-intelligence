import { useEffect, useState } from "react";
import { inspect, type State } from "./client";

const messages: Record<State, string> = {
  pending: "Checking services…",
  ready: "API live · Database ready",
  database: "API live · Database unavailable",
  invalid: "Invalid API response",
  timeout: "Service check timed out",
  unreachable: "API unreachable",
};

export function Service() {
  const [state, setState] = useState<State>("pending");
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const request = new AbortController();
    void inspect(request.signal).then((result) => {
      if (!request.signal.aborted) setState(result);
    });
    return () => request.abort();
  }, [attempt]);
  return (
    <section className="service" aria-labelledby="service">
      <div>
        <h2 id="service">Service status</h2>
        <strong role="status" className={state}>
          {messages[state]}
        </strong>
        <p>
          This check measures connectivity only. Scientific review is separate.
        </p>
      </div>
      <button
        onClick={() => {
          setState("pending");
          setAttempt((n) => n + 1);
        }}
      >
        <svg
          aria-hidden="true"
          width="18"
          height="18"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
        >
          <path d="M20 10a8 8 0 1 0-1 7M20 4v6h-6" />
        </svg>
        Retry check
      </button>
    </section>
  );
}
