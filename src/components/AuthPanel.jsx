import { useEffect, useState } from "react";
import { apiRequest } from "../services/api.js";
import { useAuth } from "../contexts/AuthContext.jsx";

const EMPTY_FORM = { full_name: "", email: "", password: "", account_type: "student" };

export default function AuthPanel() {
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState(EMPTY_FORM);
  const [company, setCompany] = useState({ name: "", website: "", industry: "", description: "" });
  const [studentProfile, setStudentProfile] = useState({ full_name: "", education_level: "", institution: "", graduation_year: "" });
  const { account, setAccount, loading, refreshAccount } = useAuth();
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (account) setStudentProfile({ full_name: account.profile?.full_name || "", education_level: account.student_profile?.education_level || "", institution: account.student_profile?.institution || "", graduation_year: account.student_profile?.graduation_year || "" });
  }, [account]);

  function updateForm(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function submitAuth(event) {
    event.preventDefault();
    setSaving(true); setError(""); setMessage("");
    try {
      if (mode === "signup") {
        const result = await apiRequest("/api/v1/auth/signup", { method: "POST", body: JSON.stringify(form) });
        setMessage(result.message);
        if (result.authenticated) await refreshAccount();
      } else {
        await apiRequest("/api/v1/auth/login", { method: "POST", body: JSON.stringify({ email: form.email, password: form.password }) });
        await refreshAccount();
        setMessage("You are signed in.");
      }
      setForm(EMPTY_FORM);
    } catch (err) {
      setError(err.message || "Unable to complete authentication.");
    } finally { setSaving(false); }
  }

  async function saveStudentProfile(event) {
    event.preventDefault(); setSaving(true); setError(""); setMessage("");
    try {
      await apiRequest("/api/v1/auth/me", { method: "PATCH", body: JSON.stringify({ ...studentProfile, graduation_year: studentProfile.graduation_year ? Number(studentProfile.graduation_year) : null }) });
      setMessage("Your profile has been updated.");
      await refreshAccount();
    } catch (err) { setError(err.message || "Profile update failed."); }
    finally { setSaving(false); }
  }

  async function submitCompany(event) {
    event.preventDefault(); setSaving(true); setError(""); setMessage("");
    try {
      const result = await apiRequest("/api/v1/auth/company-onboarding", { method: "POST", body: JSON.stringify(company) });
      setMessage(`${result.message} Your company status is pending review.`);
      await refreshAccount();
    } catch (err) { setError(err.message || "Company registration failed."); }
    finally { setSaving(false); }
  }

  async function signOut() {
    setSaving(true); setError("");
    try {
      await apiRequest("/api/v1/auth/logout", { method: "POST" });
      setAccount(null); setMessage("You have signed out.");
    } catch (err) { setError(err.message || "Sign out failed."); }
    finally { setSaving(false); }
  }

  const profile = account?.profile;
  const role = profile?.role || "student";

  return (
    <div className="cc-auth-wrap">
      <button className="cc-auth-trigger" type="button" onClick={() => { setOpen((value) => !value); setError(""); }} aria-expanded={open}>
        <span className="cc-auth-avatar">{account ? (profile?.full_name || account.user?.email || "U").slice(0, 1).toUpperCase() : "↗"}</span>
        <span className="cc-auth-trigger__label">{loading ? "Checking…" : account ? (profile?.full_name || "My account") : "Sign in"}</span>
        <span aria-hidden="true">⌄</span>
      </button>

      {open && (
        <section className="cc-auth-popover" aria-label="Account and authentication">
          <div className="cc-auth-popover__top">
            <div><span className="cc-auth-kicker">CAREERCOMPASS ACCOUNT</span><h2>{account ? "Your workspace" : mode === "login" ? "Welcome back" : "Create your account"}</h2></div>
            <button className="cc-auth-close" type="button" onClick={() => setOpen(false)} aria-label="Close account panel">×</button>
          </div>

          {error && <div className="cc-auth-alert cc-auth-alert--error" role="alert">{error}</div>}
          {message && <div className="cc-auth-alert" role="status">{message}</div>}

          {account ? (
            <div className="cc-account-summary">
              <div className="cc-account-identity"><span className="cc-auth-avatar cc-auth-avatar--large">{(profile?.full_name || "U").slice(0, 1).toUpperCase()}</span><div><strong>{profile?.full_name || "CareerCompass user"}</strong><span>{account.user?.email}</span></div></div>
              <div className="cc-account-role"><span>Account type</span><strong>{role === "company" ? "Company" : role === "admin" ? "Administrator" : "Student"}</strong></div>
              {role === "company" && account.company_memberships?.[0]?.companies && (
                <div className="cc-account-role"><span>Company</span><strong>{account.company_memberships[0].companies.name}</strong><small>Verification: {account.company_memberships[0].companies.verification_status}</small></div>
              )}
              {role === "student" && (
                <>
                <form className="cc-auth-form" onSubmit={saveStudentProfile}>
                  <div className="cc-auth-form__heading"><strong>Your student profile</strong><span>Keep your education details ready for course and job matching.</span></div>
                  <label>Full name<input required minLength="2" maxLength="120" value={studentProfile.full_name} onChange={(e) => setStudentProfile({ ...studentProfile, full_name: e.target.value })} /></label>
                  <label>Education level<input maxLength="120" value={studentProfile.education_level} onChange={(e) => setStudentProfile({ ...studentProfile, education_level: e.target.value })} placeholder="e.g. BTech, BSc, Diploma" /></label>
                  <label>Institution<input maxLength="180" value={studentProfile.institution} onChange={(e) => setStudentProfile({ ...studentProfile, institution: e.target.value })} placeholder="College or university" /></label>
                  <label>Graduation year<input type="number" min="1950" max="2100" value={studentProfile.graduation_year} onChange={(e) => setStudentProfile({ ...studentProfile, graduation_year: e.target.value })} placeholder="e.g. 2027" /></label>
                  <button className="cc-auth-submit" disabled={saving}>{saving ? "Saving…" : "Save student profile"}</button>
                </form>
                <form className="cc-auth-form" onSubmit={submitCompany}>
                  <div className="cc-auth-form__heading"><strong>Register a company account</strong><span>Use this account to create your employer workspace. Company access remains pending verification.</span></div>
                  <label>Company name<input required minLength="2" maxLength="180" value={company.name} onChange={(e) => setCompany({ ...company, name: e.target.value })} placeholder="Your organisation" /></label>
                  <label>Website (optional)<input type="url" value={company.website} onChange={(e) => setCompany({ ...company, website: e.target.value })} placeholder="https://example.com" /></label>
                  <label>Industry<input value={company.industry} onChange={(e) => setCompany({ ...company, industry: e.target.value })} placeholder="e.g. Information Technology" /></label>
                  <label>Company description<textarea rows="2" value={company.description} onChange={(e) => setCompany({ ...company, description: e.target.value })} placeholder="What does your company do?" /></label>
                  <button className="cc-auth-submit" disabled={saving}>{saving ? "Submitting…" : "Submit company profile"}</button>
                </form>
                </>
              )}
              <button className="cc-auth-secondary" type="button" onClick={signOut} disabled={saving}>{saving ? "Please wait…" : "Sign out"}</button>
            </div>
          ) : (
            <>
              <div className="cc-auth-tabs"><button type="button" className={mode === "login" ? "is-active" : ""} onClick={() => { setMode("login"); setError(""); setMessage(""); }}>Sign in</button><button type="button" className={mode === "signup" ? "is-active" : ""} onClick={() => { setMode("signup"); setError(""); setMessage(""); }}>Create account</button></div>
              <form className="cc-auth-form" onSubmit={submitAuth}>
                {mode === "signup" && <>
                  <label>Full name<input required name="full_name" minLength="2" maxLength="120" value={form.full_name} onChange={updateForm} placeholder="Your name" autoComplete="name" /></label>
                  <label>Account type<select name="account_type" value={form.account_type} onChange={updateForm}><option value="student">Student</option><option value="company">Company / Employer</option></select></label>
                </>}
                <label>Email address<input required type="email" name="email" value={form.email} onChange={updateForm} placeholder="you@example.com" autoComplete="email" /></label>
                <label>Password<input required type="password" name="password" minLength={mode === "signup" ? 8 : 1} value={form.password} onChange={updateForm} placeholder={mode === "signup" ? "At least 8 characters" : "Your password"} autoComplete={mode === "signup" ? "new-password" : "current-password"} /></label>
                <button className="cc-auth-submit" disabled={saving}>{saving ? "Please wait…" : mode === "login" ? "Sign in securely" : "Create account"}</button>
              </form>
              <p className="cc-auth-footnote">Your session is held in secure, HttpOnly cookies. Passwords and tokens are never stored in browser local storage.</p>
            </>
          )}
        </section>
      )}
    </div>
  );
}
