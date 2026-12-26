import { useEffect, useMemo, useState } from "react";
import { API_BASE, fetchServices } from "./services/api";

const fieldStyle = {
  width: "100%", padding: "11px 12px", border: "1px solid #dfe7df",
  borderRadius: 9, background: "#fff", color: "#29392e", font: "inherit",
  fontSize: 13, boxSizing: "border-box"
};
const labelStyle = { display: "block", fontSize: 11, fontWeight: 700, color: "#536258", margin: "14px 0 6px" };
const buttonStyle = { border: 0, borderRadius: 9, padding: "11px 16px", background: "#1f7952", color: "#fff", fontWeight: 700, cursor: "pointer" };

export default function AdminPanel() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState("");
  const [services, setServices] = useState([]);
  const [serviceId, setServiceId] = useState("");
  const [service, setService] = useState(null);
  const [summary, setSummary] = useState("");
  const [portal, setPortal] = useState("");
  const [eligibility, setEligibility] = useState("[]");
  const [requirements, setRequirements] = useState("[]");
  const [scenarios, setScenarios] = useState("{}");
  const [process, setProcess] = useState("[]");
  const [sources, setSources] = useState("");
  const [confirmReviewed, setConfirmReviewed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    fetchServices({ state: "Tamil Nadu" })
      .then(data => setServices(data.items || []))
      .catch(() => setError("Could not load the service catalogue."));
  }, []);

  const selected = useMemo(() => services.find(item => item.service_id === serviceId), [services, serviceId]);

  async function chooseService(id) {
    setServiceId(id);
    setService(null);
    setNotice("");
    if (!id) return;
    try {
      const response = await fetch(API_BASE + "/api/services/" + encodeURIComponent(id));
      if (!response.ok) throw new Error("Could not load service details.");
      const data = await response.json();
      setService(data);
      setSummary(data.summary || "");
      setPortal(data.portal || "");
      setEligibility(JSON.stringify(data.eligibility || [], null, 2));
      setRequirements(JSON.stringify(data.requirements || [], null, 2));
      setScenarios(JSON.stringify(data.scenarios || {}, null, 2));
      setProcess(JSON.stringify(data.process || [], null, 2));
      setSources((data.sources || []).map(source => source.title + " | " + source.url).join("\n"));
      setConfirmReviewed(false);
    } catch (e) { setError(e.message); }
  }

  async function login(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      const response = await fetch(API_BASE + "/api/admin/login", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password })
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "Admin sign-in failed.");
      setToken(data.access_token);
      setPassword("");
      setNotice("Signed in. Your admin session is held only in this page and expires automatically.");
    } catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }

  async function publish(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      if (!service || !selected) throw new Error("Choose a service first.");
      if (!confirmReviewed) throw new Error("Confirm that you personally checked every source and detail against the official portal.");
      const parse = (value, name) => {
        try { return JSON.parse(value); }
        catch { throw new Error(name + " must contain valid JSON."); }
      };
      const parsedSources = sources.split("\n").map(line => line.trim()).filter(Boolean).map(line => {
        const split = line.split("|");
        if (split.length < 2) throw new Error("Each source line must be: title | https://official.gov.in/page");
        return {
          title: split[0].trim(), url: split.slice(1).join("|").trim(),
          verification_status: "verified", verified_by: username,
          verified_at: new Date().toISOString().slice(0, 10)
        };
      });
      const payload = {
        service_name: service.service_name, state: service.state, summary,
        portal, eligibility: parse(eligibility, "Eligibility"),
        requirements: parse(requirements, "Requirements"),
        scenarios: parse(scenarios, "Scenarios"),
        process: parse(process, "Process"), sources: parsedSources
      };
      const response = await fetch(API_BASE + "/api/admin/services/" + encodeURIComponent(serviceId) + "/publish", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: "Bearer " + token },
        body: JSON.stringify(payload)
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "Publishing failed.");
      setNotice("Published " + service.service_name + " as version " + data.version + ".");
      await chooseService(serviceId);
    } catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }

  const textArea = (value, setter, rows = 5) => <textarea value={value} onChange={e => setter(e.target.value)} rows={rows} style={{ ...fieldStyle, resize: "vertical", fontFamily: "ui-monospace, monospace", lineHeight: 1.5 }} />;
  return <section className="content-page">
    <div className="eyebrow"> <span>ADMINISTRATOR WORKSPACE</span></div>
    <h1>Source review & publishing</h1>
    <p className="page-subtitle">Only publish information after checking the current instructions on official government websites. This page does not make you a government representative.</p>
    {error && <div role="alert" style={{ marginTop: 18, padding: 12, borderRadius: 9, background: "#fff1ef", color: "#9d342b", fontSize: 12 }}>{error}</div>}
    {notice && <div role="status" style={{ marginTop: 18, padding: 12, borderRadius: 9, background: "#edf7ef", color: "#286342", fontSize: 12 }}>{notice}</div>}
    {!token ? <form onSubmit={login} style={{ marginTop: 24, maxWidth: 460, padding: 22, background: "#fff", border: "1px solid #e6ebe5", borderRadius: 14 }}>
      <h2 style={{ margin: "0 0 6px", fontSize: 17 }}>Administrator sign-in</h2>
      <p style={{ margin: "0 0 16px", color: "#718078", fontSize: 12, lineHeight: 1.6 }}>Admin credentials must be configured privately in the backend host. Never share them in chat or commit them to GitHub.</p>
      <label style={labelStyle}>Username</label><input required autoComplete="username" value={username} onChange={e => setUsername(e.target.value)} style={fieldStyle}/>
      <label style={labelStyle}>Password</label><input required type="password" autoComplete="current-password" value={password} onChange={e => setPassword(e.target.value)} style={fieldStyle}/>
      <button disabled={busy} style={{ ...buttonStyle, marginTop: 18, opacity: busy ? .6 : 1 }}>{busy ? "Signing in…" : "Sign in"}</button>
    </form> : <form onSubmit={publish} style={{ marginTop: 24, maxWidth: 760, padding: 22, background: "#fff", border: "1px solid #e6ebe5", borderRadius: 14 }}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "center" }}>
        <strong style={{ fontSize: 14 }}>Signed in as {username}</strong>
        <button type="button" onClick={() => { setToken(""); setUsername(""); setPassword(""); }} style={{ ...buttonStyle, background: "#eef4ef", color: "#315c43" }}>Sign out</button>
      </div>
      <label style={labelStyle}>Service to review</label>
      <select required value={serviceId} onChange={e => chooseService(e.target.value)} style={fieldStyle}>
        <option value="">Select a Tamil Nadu service…</option>
        {services.map(item => <option key={item.service_id} value={item.service_id}>{item.service_name} — {item.knowledge_status}</option>)}
      </select>
      {service && <>
        <label style={labelStyle}>Service summary</label><textarea required value={summary} onChange={e => setSummary(e.target.value)} rows={3} style={{ ...fieldStyle, resize: "vertical" }}/>
        <label style={labelStyle}>Official service portal (HTTPS .gov.in / .nic.in)</label><input required value={portal} onChange={e => setPortal(e.target.value)} style={fieldStyle}/>
        <label style={labelStyle}>Eligibility (JSON array)</label>{textArea(eligibility, setEligibility)}
        <label style={labelStyle}>Document requirements (JSON array)</label>{textArea(requirements, setRequirements)}
        <label style={labelStyle}>Scenario guidance (JSON object)</label>{textArea(scenarios, setScenarios)}
        <label style={labelStyle}>Application steps (JSON array)</label>{textArea(process, setProcess)}
        <label style={labelStyle}>Official sources — one per line: title | full URL</label>{textArea(sources, setSources, 4)}
        <label style={{ ...labelStyle, display: "flex", alignItems: "flex-start", gap: 9, lineHeight: 1.5, fontWeight: 500 }}>
          <input type="checkbox" checked={confirmReviewed} onChange={e => setConfirmReviewed(e.target.checked)} style={{ marginTop: 2 }}/>
          I have personally checked every source, eligibility rule, document requirement and application step against the current official government instructions.
        </label>
        <p style={{ fontSize: 11, color: "#8a6550", lineHeight: 1.6 }}>Publishing creates a permanent version and audit record. Ask an authorized adult reviewer to validate the information before making it available to citizens.</p>
        <button disabled={busy || !confirmReviewed} style={{ ...buttonStyle, marginTop: 8, opacity: busy || !confirmReviewed ? .6 : 1 }}>{busy ? "Publishing…" : "Publish verified service version"}</button>
      </>}
    </form>}
  </section>;
}
