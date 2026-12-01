import { useCallback, useEffect, useState } from "react";
import { API_BASE_URL, checkBackendHealth } from "../services/api.js";

function StatusDot({ state }) {
  const isConnected = state === "connected";
  const isChecking = state === "checking";
  return (
    <span className={`cc-status-dot ${isConnected ? "is-connected" : isChecking ? "is-checking" : "is-offline"}`} aria-hidden="true" />
  );
}

function IntegrationCard({ title, description, configured, hint }) {
  return (
    <article className="cc-integration-card">
      <div className="cc-integration-card__top">
        <div>
          <h3>{title}</h3>
          <p>{description}</p>
        </div>
        <span className={`cc-tag ${configured ? "cc-tag--ready" : "cc-tag--pending"}`}>
          {configured ? "Configured" : "Not configured"}
        </span>
      </div>
      <p className="cc-integration-card__hint">{hint}</p>
    </article>
  );
}

export default function PlatformStatus() {
  const [state, setState] = useState("checking");
  const [health, setHealth] = useState(null);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    setState("checking");
    setError("");
    try {
      const result = await checkBackendHealth();
      setHealth(result);
      setState("connected");
    } catch (err) {
      setHealth(null);
      setError(err instanceof Error ? err.message : "Unable to reach the API");
      setState("offline");
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return (
    <section className="cc-platform-page" aria-labelledby="platform-title">
      <div className="cc-page-heading">
        <div className="cc-eyebrow">YOUR WORKSPACE · PHASE 2</div>
        <h1 id="platform-title">Platform foundation</h1>
        <p>One place to check the new CareerCompass services while your existing career tools continue to work.</p>
      </div>

      <div className="cc-platform-hero">
        <div className="cc-platform-hero__copy">
          <span className="cc-platform-hero__eyebrow">BACKEND CONNECTION</span>
          <h2>CareerCompass API</h2>
          <p>Python · FastAPI · Versioned REST API</p>
          <code>{API_BASE_URL}</code>
        </div>
        <div className="cc-platform-hero__status">
          <div className="cc-status-label"><StatusDot state={state} />
            {state === "checking" ? "Checking connection" : state === "connected" ? "Service is online" : "Service unavailable"}
          </div>
          <button type="button" className="cc-button cc-button--light" onClick={refresh} disabled={state === "checking"}>
            {state === "checking" ? "Checking…" : "Check connection ↻"}
          </button>
        </div>
      </div>

      {error && (
        <div className="cc-alert" role="alert">
          <strong>Could not connect to the backend.</strong>
          <span>{error}. Start the FastAPI server and confirm VITE_API_BASE_URL and CORS settings.</span>
        </div>
      )}

      {health && (
        <div className="cc-meta-row" aria-live="polite">
          <span><strong>Environment</strong> {health.environment}</span>
          <span><strong>API</strong> {health.api_version}</span>
          <span><strong>Response</strong> Healthy</span>
        </div>
      )}

      <div className="cc-section-heading">
        <div>
          <div className="cc-eyebrow">CONFIGURATION</div>
          <h2>Connected services</h2>
        </div>
        <span className="cc-section-note">Credentials stay on the server</span>
      </div>

      <div className="cc-integration-grid">
        <IntegrationCard
          title="Supabase"
          description="PostgreSQL database and authentication"
          configured={Boolean(health?.integrations?.supabase_configured)}
          hint="Add the project URL, anon key and server-only service-role key in backend/.env, then apply both Supabase migrations. Auth uses HttpOnly session cookies."
        />
        <IntegrationCard
          title="Gemini API"
          description="AI assistant and document intelligence"
          configured={Boolean(health?.integrations?.gemini_configured)}
          hint="Gemini now powers the student resume review. Store the key in backend/.env only; it is never exposed to the React browser bundle."
        />
      </div>

      <div className="cc-preservation-card">
        <div className="cc-preservation-icon" aria-hidden="true">✓</div>
        <div>
          <h2>Existing app preserved</h2>
          <p>Your career and course assessments, advanced analysis, career dataset, pathways, job-market information, resume builder and study planner remain in the original React application. Phase 1 adds the backend foundation alongside them.</p>
        </div>
      </div>

      <div className="cc-next-card">
        <div className="cc-eyebrow">UP NEXT</div>
        <h2>AI services, resume analysis and document intelligence</h2>
        <p>Authentication, student profiles, company onboarding and the admin verification queue are now part of the platform foundation. Next we can add Gemini-powered resume analysis and the career assistant while keeping assessment scoring intact.</p>
      </div>
    </section>
  );
}
