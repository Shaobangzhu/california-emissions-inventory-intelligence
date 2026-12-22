import { useEffect, useState } from "react";
import { inspect, type State } from "./client";
import valley from "./valley.svg";

const messages: Record<State, string> = {
  pending: "Checking services…",
  ready: "API live · Database ready",
  database: "API live · Database unavailable",
  invalid: "Invalid API response",
  timeout: "Service check timed out",
  unreachable: "API unreachable",
};

export function App() {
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
    <>
      <header>
        <span className="brand">
          <svg aria-hidden="true" width="41" height="36" viewBox="0 0 41 36">
            <path
              fill="currentColor"
              d="M0 33 16 3l4 8L8 33zm12 0L27 5l14 28H30l-5-10-5 10z"
            />
          </svg>
          CEII
        </span>
        <span className="label">Independent research</span>
      </header>
      <main>
        <section className="hero">
          <div className="intro">
            <div className="label kicker">California · Air quality</div>
            <h1>
              California Emissions
              <br />
              Inventory Intelligence
            </h1>
            <p>
              Studying how travel on paved roads resuspends dust and contributes
              to primary PM10 and PM2.5 emissions.
            </p>
          </div>
          <img src={valley} alt="" />
        </section>
        <section className="details" aria-label="Research scope">
          <div>
            <h2>Study area</h2>Riverside County, CA
          </div>
          <div>
            <h2>Inventory year</h2>2023
          </div>
          <div>
            <h2>Publication</h2>Inventory not published
          </div>
        </section>
        <section className="service" aria-labelledby="service">
          <div>
            <h2 id="service">Service status</h2>
            <strong role="status" className={state}>
              {messages[state]}
            </strong>
            <p>
              This check measures connectivity only. Scientific review is
              separate.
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
      </main>
      <footer>
        Independent environmental engineering research. No government
        affiliation or endorsement.
      </footer>
    </>
  );
}
