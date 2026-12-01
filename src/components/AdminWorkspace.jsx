import { useCallback, useEffect, useState } from "react";
import { apiRequest } from "../services/api.js";

function safeHttpUrl(value) {
  try { const url = new URL(value); return ["http:", "https:"].includes(url.protocol) ? url.href : null; }
  catch { return null; }
}

export default function AdminWorkspace() {
  const [companies, setCompanies] = useState([]);
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState("");
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("pending");

  const load = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const [companyResult, overviewResult] = await Promise.allSettled([
        apiRequest(`/api/v1/admin/companies?verification_status=${filter}`),
        apiRequest("/api/v1/admin/overview"),
      ]);
      if (companyResult.status === "fulfilled") setCompanies(companyResult.value);
      else throw companyResult.reason;
      if (overviewResult.status === "fulfilled") setOverview(overviewResult.value);
    } catch (err) { setError(err.message || "Could not load the platform overview."); }
    finally { setLoading(false); }
  }, [filter]);

  useEffect(() => { load(); }, [load]);

  async function review(companyId, verificationStatus) {
    setBusyId(companyId); setError("");
    try {
      await apiRequest(`/api/v1/admin/companies/${companyId}/verification`, { method: "PATCH", body: JSON.stringify({ verification_status: verificationStatus }) });
      await load();
    } catch (err) { setError(err.message || "Could not update company status."); }
    finally { setBusyId(""); }
  }

  return (
    <section className="cc-admin-page">
      <div className="cc-employer-eyebrow">CAREERCOMPASS · PLATFORM ADMIN</div>
      <div className="cc-employer-heading"><div><h1>Review with care.</h1><p>Verify employer organisations before enabling company recruitment features.</p></div><span className="cc-employer-mark">cc</span></div>
      {overview && <section className="cc-admin-metrics" aria-label="Platform overview">{[["Students", overview.students], ["Companies", overview.companies], ["Published jobs", overview.published_jobs], ["Applications", overview.applications], ["Pending companies", overview.pending_companies], ["Assessment profiles", overview.assessment_profiles]].map(([label, value]) => <article className="cc-admin-metric" key={label}><span>{label}</span><strong>{Number(value || 0).toLocaleString()}</strong></article>)}</section>}
      <div className="cc-admin-toolbar"><div><strong>Company verification</strong><span>Review submitted organisation profiles.</span></div><select value={filter} onChange={(event) => setFilter(event.target.value)}><option value="pending">Pending review</option><option value="verified">Verified</option><option value="rejected">Rejected</option><option value="all">All companies</option></select></div>
      {error && <div className="cc-auth-alert cc-auth-alert--error" role="alert">{error}</div>}
      {loading ? <div className="cc-admin-empty">Loading company requests…</div> : companies.length === 0 ? <div className="cc-admin-empty"><strong>All clear for now.</strong><span>No companies match this filter.</span></div> : (
        <div className="cc-admin-list">{companies.map((company) => (
          <article className="cc-admin-company" key={company.id}>
            <div className="cc-admin-company__head"><div><h2>{company.name}</h2><p>{company.industry || "Industry not provided"}</p></div><span className={`cc-employer-status cc-employer-status--${company.verification_status}`}>{company.verification_status}</span></div>
            {safeHttpUrl(company.website) && <a href={safeHttpUrl(company.website)} target="_blank" rel="noreferrer">{company.website}</a>}
            {company.description && <p className="cc-admin-description">{company.description}</p>}
            <div className="cc-admin-actions">{company.verification_status !== "verified" && <button disabled={busyId === company.id} onClick={() => review(company.id, "verified")}>{busyId === company.id ? "Saving…" : "Approve company"}</button>}{company.verification_status !== "rejected" && <button className="cc-admin-reject" disabled={busyId === company.id} onClick={() => review(company.id, "rejected")}>Reject</button>}</div>
          </article>
        ))}</div>
      )}
    </section>
  );
}
