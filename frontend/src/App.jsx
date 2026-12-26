import { useEffect, useRef, useState } from "react";
import {
  ArrowUp, AudioLines, Bot, Check, ChevronDown, CircleHelp, Clock3,
  FileCheck2, FileText, Globe2, Headphones, Landmark, Languages,
  LockKeyhole, Menu, MessageCircle, Mic, Plus, Search, ShieldCheck,
  Sparkles, Volume2, X
} from "lucide-react";
import { sendChatMessage, fetchServices, fetchService } from "./services/api";
import AdminPanel from "./AdminPanel.jsx";

const copy = {
  English: {
    greeting: "Vanakkam! How can I help you today?",
    subtitle: "Tell me what you need. I'll help you understand the right government service and guide you through it.",
    placeholder: "Type your question here...",
    suggestions: ["I want to apply for a PAN card", "How do I add a family member to my ration card?", "I need an income certificate"],
    welcome: "Your friendly guide to government services",
    newChat: "New conversation",
    assistant: "Makkal Thunai",
    services: "Government services",
    applications: "My applications",
    documents: "Document assistant",
    help: "Help & support",
    privacy: "Your privacy matters",
    privacyText: "Never share OTPs, passwords or full identity numbers in this chat.",
    online: "Ready to help",
    listening: "Listening… speak now",
    send: "Send message",
    voice: "Use voice input",
    error: "I couldn't reach the AI service. Please check that the backend is running and try again.",
    you: "You",
    thinking: "Makkal Thunai is thinking…",
    sourceNote: "Guidance should be checked against the official government portal before you act.",
    safety: "You stay in control. Authentication, payment and final submission are completed by you on the official portal.",
    language: "Language",
    admin: "Admin review"
  },
  தமிழ்: {
    greeting: "வணக்கம்! இன்று நான் உங்களுக்கு எப்படி உதவலாம்?",
    subtitle: "உங்களுக்கு என்ன உதவி வேண்டும் என்று சொல்லுங்கள். சரியான அரசு சேவையை கண்டறிந்து வழிகாட்டுகிறேன்.",
    placeholder: "உங்கள் கேள்வியை இங்கே எழுதுங்கள்...",
    suggestions: ["புதிய PAN அட்டை பெற வேண்டும்", "குடும்ப உறுப்பினரை ரேஷன் அட்டையில் சேர்ப்பது எப்படி?", "வருமானச் சான்றிதழ் வேண்டும்"],
    welcome: "அரசு சேவைகளுக்கான உங்கள் எளிய வழிகாட்டி",
    newChat: "புதிய உரையாடல்",
    assistant: "மக்கள் துணை",
    services: "அரசு சேவைகள்",
    applications: "எனது விண்ணப்பங்கள்",
    documents: "ஆவண உதவியாளர்",
    help: "உதவி & ஆதரவு",
    privacy: "உங்கள் தனியுரிமை முக்கியம்",
    privacyText: "OTP, கடவுச்சொல் அல்லது முழு அடையாள எண்ணை இங்கே பகிர வேண்டாம்.",
    online: "உதவத் தயார்",
    listening: "கேட்கிறது… பேசுங்கள்",
    send: "செய்தி அனுப்பு",
    voice: "குரல் உள்ளீடு",
    error: "AI சேவையை அணுக முடியவில்லை. Backend இயங்குகிறதா எனச் சரிபார்த்து மீண்டும் முயற்சிக்கவும்.",
    you: "நீங்கள்",
    thinking: "மக்கள் துணை யோசிக்கிறது…",
    sourceNote: "செயல்படுவதற்கு முன் அதிகாரப்பூர்வ அரசு இணையதளத்தில் தகவலைச் சரிபார்க்கவும்.",
    safety: "கட்டுப்பாடு உங்களிடமே இருக்கும். OTP, பணம் செலுத்துதல் மற்றும் இறுதி சமர்ப்பிப்பை அதிகாரப்பூர்வ இணையதளத்தில் நீங்களே செய்ய வேண்டும்.",
    language: "மொழி",
    admin: "நிர்வாக மதிப்பாய்வு"
  }
};

const navItems = [
  { id: "assistant", icon: MessageCircle, key: "assistant" },
  { id: "services", icon: Landmark, key: "services" },
  { id: "applications", icon: FileCheck2, key: "applications" },
  { id: "documents", icon: FileText, key: "documents" },
  { id: "admin", icon: LockKeyhole, key: "admin" }
];

const serviceCards = [
  { title: "PAN Card", tamil: "பான் அட்டை", detail: "New application and correction guidance", icon: FileText, color: "mint", prompt: "I want to apply for a new PAN card." },
  { title: "Ration Card", tamil: "குடும்ப அட்டை", detail: "Family member changes and guidance", icon: Landmark, color: "peach", prompt: "I need help with my ration card." },
  { title: "Aadhaar", tamil: "ஆதார்", detail: "Understand available update services", icon: ShieldCheck, color: "lavender", prompt: "I need guidance about Aadhaar services." },
  { title: "Certificates", tamil: "சான்றிதழ்கள்", detail: "Income, community and other certificates", icon: FileCheck2, color: "yellow", prompt: "I need help applying for a certificate." }
];

function App() {
  const [language, setLanguage] = useState("English");
  const [active, setActive] = useState("assistant");
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notice, setNotice] = useState("");
  const [catalogue, setCatalogue] = useState([]);
  const [catalogueLoading, setCatalogueLoading] = useState(false);
  const [catalogueError, setCatalogueError] = useState("");
  const [catalogueQuery, setCatalogueQuery] = useState("");
  const [serviceDetail, setServiceDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState("");
  const [sessionId, setSessionId] = useState(() => {
    const saved = window.localStorage.getItem("makkal_thunai_session");
    if (saved) return saved;
    const created = crypto.randomUUID?.() || String(Date.now());
    window.localStorage.setItem("makkal_thunai_session", created);
    return created;
  });
  const bottomRef = useRef(null);
  const inputRef = useRef(null);
  const t = copy[language];

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, busy]);
  useEffect(() => { document.documentElement.lang = language === "தமிழ்" ? "ta" : "en"; }, [language]);

  useEffect(() => {
    if (active !== "services") return;
    let cancelled = false;
    setCatalogueLoading(true);
    setCatalogueError("");
    fetchServices({ query: catalogueQuery }).then(data => {
      if (!cancelled) setCatalogue(data.items || []);
    }).catch(() => {
      if (!cancelled) setCatalogueError(language === "தமிழ்" ? "சேவை பட்டியலை ஏற்ற முடியவில்லை. Backend இணைப்பைச் சரிபார்க்கவும்." : "The live service catalogue is unavailable. Check the backend connection.");
    }).finally(() => { if (!cancelled) setCatalogueLoading(false); });
    return () => { cancelled = true; };
  }, [active, catalogueQuery, language]);

  async function openService(serviceId) {
    setServiceDetail(null);
    setDetailError("");
    setDetailLoading(true);
    setActive("service-detail");
    try {
      const data = await fetchService(serviceId);
      setServiceDetail(data);
    } catch (error) {
      setDetailError(error.message || "Unable to load service details.");
    } finally {
      setDetailLoading(false);
    }
  }

  async function submitMessage(text = input) {
    const value = text.trim();
    if (!value || busy) return;
    setNotice("");
    setInput("");
    setActive("assistant");
    setMessages(prev => [...prev, { role: "user", content: value }]);
    setBusy(true);
    try {
      const result = await sendChatMessage({ message: value, language, sessionId, history: messages.slice(-8) });
      setMessages(prev => [...prev, {
        role: "assistant",
        content: result.reply,
        sources: result.sources || [],
        safety: result.safety_notice,
        taskPlan: result.task_plan || [],
        taskStatus: result.task_status,
        currentStep: result.current_step,
        nextStep: result.next_step
      }]);
    } catch {
      setNotice(t.error);
    } finally {
      setBusy(false);
      inputRef.current?.focus();
    }
  }

  function startVoice() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setNotice(language === "தமிழ்" ? "இந்த உலாவியில் குரல் உள்ளீடு ஆதரிக்கப்படவில்லை." : "Voice input is not supported in this browser. Try Chrome.");
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.lang = language === "தமிழ்" ? "ta-IN" : "en-IN";
    recognition.interimResults = false;
    recognition.onstart = () => { setListening(true); setNotice(""); };
    recognition.onresult = event => setInput(current => current ? current + " " + event.results[0][0].transcript : event.results[0][0].transcript);
    recognition.onerror = () => setNotice(language === "தமிழ்" ? "குரல் உள்ளீட்டைப் பெற முடியவில்லை. மீண்டும் முயற்சிக்கவும்." : "Couldn't capture your voice. Please try again.");
    recognition.onend = () => setListening(false);
    recognition.start();
  }

  function speak(text) {
    if (!("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = language === "தமிழ்" ? "ta-IN" : "en-IN";
    window.speechSynthesis.speak(utterance);
  }

  function newChat() {
    setMessages([]);
    const nextSession = crypto.randomUUID?.() || String(Date.now());
    setSessionId(nextSession);
    window.localStorage.setItem("makkal_thunai_session", nextSession);
    setNotice("");
    setInput("");
    setActive("assistant");
    setMobileOpen(false);
  }

  const Sidebar = () => (
    <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
      <div className="brand">
        <div className="brand-mark"><Landmark size={21} strokeWidth={2.2} /></div>
        <div><div className="brand-name">மக்கள் துணை</div><div className="brand-en">MAKKAL THUNAI</div></div>
        <button className="icon-button mobile-close" onClick={() => setMobileOpen(false)} aria-label="Close menu"><X size={19}/></button>
      </div>
      <button className="new-chat" onClick={newChat}><Plus size={17}/>{t.newChat}</button>
      <div className="nav-label">WORKSPACE</div>
      <nav className="side-nav">
        {navItems.map(item => {
          const Icon = item.icon;
          return <button key={item.id} className={`nav-item ${active === item.id ? "active" : ""}`} onClick={() => { setActive(item.id); setMobileOpen(false); }}>
            <Icon size={18}/><span>{t[item.key]}</span>{item.id === "assistant" && <span className="nav-dot"/>}
          </button>;
        })}
      </nav>
      <div className="sidebar-spacer"/>
      <div className="privacy-card">
        <div className="privacy-icon"><LockKeyhole size={17}/></div>
        <div className="privacy-title">{t.privacy}</div>
        <p>{t.privacyText}</p>
        <a href="https://www.india.gov.in/" target="_blank" rel="noreferrer">India.gov.in <span>↗</span></a>
      </div>
      <div className="sidebar-footer"><span className="status-dot"/>{t.online}<span className="version">V1.0</span></div>
    </aside>
  );

  return <div className="app-shell">
    <Sidebar />
    {mobileOpen && <button className="mobile-scrim" onClick={() => setMobileOpen(false)} aria-label="Close navigation"/>}
    <main className="main-area">
      <header className="topbar">
        <div className="topbar-left">
          <button className="icon-button menu-trigger" onClick={() => setMobileOpen(true)} aria-label="Open menu"><Menu size={20}/></button>
          <div className="breadcrumb">Home <span>/</span> <strong>{t[active] || t.assistant}</strong></div>
        </div>
        <div className="topbar-actions">
          <div className="language-control"><Languages size={16}/><span>{t.language}</span>
            <select value={language} onChange={e => setLanguage(e.target.value)} aria-label="Choose language">
              <option>English</option><option>தமிழ்</option>
            </select><ChevronDown size={13}/>
          </div>
          <div className="profile-avatar" title="Guest profile">G</div>
        </div>
      </header>

      {active === "assistant" && <section className="chat-page">
        <div className="chat-heading">
          <div className="eyebrow"><Sparkles size={14}/> YOUR DIGITAL PUBLIC SERVICE COMPANION</div>
          <h1>{t.welcome}</h1>
          <p>{t.subtitle}</p>
        </div>

        <div className={`conversation ${messages.length ? "has-messages" : ""}`}>
          {messages.length === 0 ? <div className="welcome-panel">
            <div className="assistant-orb"><div className="orb-inner"><Bot size={35}/></div><span className="orb-spark"><Sparkles size={14}/></span></div>
            <h2>{t.greeting}</h2>
            <p>{t.subtitle}</p>
            <div className="suggestion-grid">
              {t.suggestions.map((s, i) => <button className="suggestion-card" key={s} onClick={() => submitMessage(s)}>
                <span className="suggestion-icon">{i === 0 ? <FileText size={17}/> : i === 1 ? <Landmark size={17}/> : <FileCheck2 size={17}/>}</span>
                <span>{s}</span><ArrowUp size={15} className="suggestion-arrow"/>
              </button>)}
            </div>
          </div> : <div className="message-list">
            {messages.map((m, i) => <div className={`message-row ${m.role}`} key={i}>
              <div className={`message-avatar ${m.role}`}>{m.role === "assistant" ? <Bot size={17}/> : "You"}</div>
              <div className="message-content">
                <div className="message-meta">{m.role === "assistant" ? t.assistant : t.you}<span>·</span><span>{m.role === "assistant" ? "AI assistant" : "Just now"}</span></div>
                <div className="message-bubble">{m.content}</div>
                {m.role === "assistant" && m.taskPlan?.length > 0 && <div className="agent-task-panel">
                  <div className="agent-task-heading"><Sparkles size={14}/> Working on your goal <span>{m.taskStatus === "waiting_for_user" ? "Needs your answer" : "In progress"}</span></div>
                  <ol>{m.taskPlan.map((step, index) => <li key={step.id || index} className={step.status}>
                    <span className="agent-step-mark">{step.status === "completed" ? "✓" : index + 1}</span>
                    <span>{step.label}</span>
                    <small>{step.status.replaceAll("_", " ")}</small>
                  </li>)}</ol>
                  {m.nextStep && <p className="agent-next-step"><strong>Next:</strong> {m.nextStep}</p>}
                </div>}
                {m.role === "assistant" && <><div className="message-tools"><button onClick={() => speak(m.content)}><Volume2 size={14}/> Listen</button></div>{m.sources?.length > 0 && <div className="message-sources"><strong>Official sources</strong>{m.sources.map((source, index) => <a key={index} href={source.url} target="_blank" rel="noreferrer">{source.title} ↗</a>)}</div>}{m.safety && <div className="message-safety"><ShieldCheck size={14}/><span>{m.safety}</span></div>}</>}
              </div>
            </div>)}
            {busy && <div className="message-row assistant"><div className="message-avatar assistant"><Bot size={17}/></div><div className="typing">{t.thinking}<span/><span/><span/></div></div>}
            <div ref={bottomRef}/>
          </div>}
        </div>

        <div className="composer-wrap">
          {notice && <div className="notice"><CircleHelp size={15}/>{notice}<button onClick={() => setNotice("")} aria-label="Dismiss"><X size={14}/></button></div>}
          <form className="composer" onSubmit={e => { e.preventDefault(); submitMessage(); }}>
            <textarea ref={inputRef} value={input} onChange={e => setInput(e.target.value)} onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submitMessage(); } }} placeholder={t.placeholder} rows={1} aria-label="Message Makkal Thunai"/>
            <div className="composer-actions">
              <span className="composer-hint"><LockKeyhole size={12}/> Private conversation</span>
              <div className="composer-buttons">
                <button type="button" className={`voice-button ${listening ? "listening" : ""}`} onClick={startVoice} aria-label={t.voice} title={t.voice}><Mic size={17}/></button>
                <button type="submit" className="send-button" disabled={!input.trim() || busy} aria-label={t.send}><ArrowUp size={19}/></button>
              </div>
            </div>
          </form>
          <div className="composer-disclaimer"><ShieldCheck size={13}/>{t.safety}</div>
        </div>
      </section>}

      {active === "services" && <section className="content-page">
        <div className="eyebrow"><Landmark size={14}/> SERVICE DIRECTORY</div>
        <h1>{t.services}</h1><p className="page-subtitle">Explore common services or ask the assistant to find the right process for you.</p>
        <div className="catalogue-toolbar">
          <div className="catalogue-search"><Search size={16}/><input value={catalogueQuery} onChange={e => setCatalogueQuery(e.target.value)} placeholder={language === "தமிழ்" ? "சேவைகளைத் தேடுங்கள்..." : "Search government services..."} aria-label="Search government services"/></div>
          <span className="catalogue-count">{catalogue.length} {language === "தமிழ்" ? "சேவைகள்" : "services"}</span>
        </div>
        {catalogueLoading && <div className="catalogue-state">{language === "தமிழ்" ? "சேவைகளை ஏற்றுகிறது..." : "Loading service entries..."}</div>}
        {catalogueError && <div className="catalogue-state error-state">{catalogueError}</div>}
        {!catalogueLoading && !catalogueError && catalogue.length === 0 && <div className="catalogue-state">{language === "தமிழ்" ? "சேவைகள் எதுவும் கிடைக்கவில்லை." : "No services found. Try another search."}</div>}
        <div className="service-grid">{catalogue.map((service, index) => {
          const palettes = ["mint", "peach", "lavender", "yellow"];
          const Icon = service.service_id && service.service_id.includes("ration") ? Landmark : FileText;
          return <button className="service-card" key={service.service_id} onClick={() => openService(service.service_id)}>
            <div className={"service-icon " + palettes[index % palettes.length]}><Icon size={22}/></div>
            <div className="service-title">{service.service_name}</div>
            <p>{service.summary || (language === "தமிழ்" ? "இந்த சேவைக்கான வழிகாட்டலைப் பெறுங்கள்." : "Get step-by-step guidance for this service.")}</p>
            <span className="service-link">{language === "தமிழ்" ? "உதவி கேளுங்கள்" : "Ask assistant"} <ArrowUp size={14}/></span>
            {service.sources && service.sources.length > 0 && <span className="catalogue-source">{language === "தமிழ்" ? "அதிகாரப்பூர்வ ஆதாரங்கள்" : "Official references available"}</span>}
          </button>;
        })}</div>
        <div className="official-note"><ShieldCheck size={18}/><div><strong>Use official government websites</strong><p>Makkal Thunai provides guidance. Always verify requirements and complete authentication and submission on the official portal.</p></div></div>
      </section>}

{active === "service-detail" && <section className="content-page service-detail-page">
        <button className="detail-back" onClick={() => setActive("services")}>← {language === "தமிழ்" ? "சேவைகளுக்குத் திரும்பு" : "Back to services"}</button>
        {detailLoading && <div className="catalogue-state">{language === "தமிழ்" ? "சேவை விவரங்களை ஏற்றுகிறது..." : "Loading service details..."}</div>}
        {detailError && <div className="catalogue-state error-state">{detailError}</div>}
        {serviceDetail && <>
          <div className="eyebrow"><Landmark size={14}/> {language === "தமிழ்" ? "அரசு சேவை வழிகாட்டி" : "GOVERNMENT SERVICE GUIDE"}</div>
          <h1>{serviceDetail.service_name}</h1>
          <p className="page-subtitle">{serviceDetail.summary}</p>
          <div className={serviceDetail.knowledge_status === "verified" ? "knowledge-status verified" : "knowledge-status review"}>
            <ShieldCheck size={16}/>
            {serviceDetail.knowledge_status === "verified" ? (language === "தமிழ்" ? "ஆதாரங்கள் சரிபார்க்கப்பட்டன" : "Sources verified") : (language === "தமிழ்" ? "சில தகவல்களுக்கு மறுஆய்வு தேவை" : "Some information needs review")}
            {serviceDetail.last_verified && <span> · {language === "தமிழ்" ? "கடைசியாகச் சரிபார்த்தது" : "Last reviewed"}: {serviceDetail.last_verified}</span>}
            <span> · v{serviceDetail.current_version}</span>
          </div>
          <div className="detail-section"><h2>{language === "தமிழ்" ? "தகுதி" : "Eligibility"}</h2>
            {serviceDetail.eligibility?.length ? <ul>{serviceDetail.eligibility.map((item, i) => <li key={i}><strong>{item.title || item.label || "Requirement"}</strong>{item.description ? ": " + item.description : ""}</li>)}</ul> : <p>{language === "தமிழ்" ? "தகுதி விவரங்கள் இன்னும் உறுதிப்படுத்தப்படவில்லை. அதிகாரப்பூர்வ இணையதளத்தில் சரிபார்க்கவும்." : "Eligibility details have not yet been confirmed. Check the official portal."}</p>}
          </div>
          <div className="detail-section"><h2>{language === "தமிழ்" ? "தேவையான ஆவணங்கள்" : "Document checklist"}</h2>
            {serviceDetail.requirements?.length ? <ul className="document-checklist">{serviceDetail.requirements.map((item, i) => <li key={i}><span className="check-outline">✓</span><div><strong>{item.title || item.name || "Document"}</strong>{item.description && <p>{item.description}</p>}{item.applies_to && <small>{item.applies_to}</small>}</div></li>)}</ul> : <p>{language === "தமிழ்" ? "இந்த சேவைக்கான ஆவணப் பட்டியல் உறுதிப்படுத்தப்படவில்லை." : "A complete document checklist is not yet verified for this service."}</p>}
          </div>
          <div className="detail-section"><h2>{language === "தமிழ்" ? "செயல்முறை" : "Application steps"}</h2>
            {serviceDetail.process?.length ? <ol>{serviceDetail.process.map((step, i) => <li key={i}>{step}</li>)}</ol> : <p>{language === "தமிழ்" ? "செயல்முறை விவரங்கள் இல்லை." : "No verified steps are available yet."}</p>}
          </div>
          <div className="detail-section"><h2>{language === "தமிழ்" ? "அதிகாரப்பூர்வ ஆதாரங்கள்" : "Official sources"}</h2>
            {serviceDetail.sources?.map((source, i) => <div className="detail-source" key={i}><a href={source.url} target="_blank" rel="noreferrer">{source.title}</a><p>{source.supports || source.verification_status || "Source reference"}</p></div>)}
          </div>
          <a className="official-portal-link" href={serviceDetail.portal} target="_blank" rel="noreferrer">{language === "தமிழ்" ? "அதிகாரப்பூர்வ இணையதளத்தைத் திற" : "Open official government portal"} ↗</a>
          <div className="official-note"><ShieldCheck size={18}/><div><strong>{language === "தமிழ்" ? "பாதுகாப்பான விண்ணப்பம்" : "Stay in control"}</strong><p>{language === "தமிழ்" ? "OTP, கடவுச்சொல், பணம் செலுத்துதல் மற்றும் இறுதி சமர்ப்பிப்பை அதிகாரப்பூர்வ இணையதளத்தில் நீங்களே செய்யுங்கள்." : "Enter OTPs, passwords, payments and final submission only on the official government portal yourself."}</p></div></div>
        </>}
      </section>}

            {active === "applications" && <section className="content-page empty-page">
        <div className="empty-icon"><Clock3 size={27}/></div><h1>{t.applications}</h1>
        <p className="page-subtitle">Your application guidance history will appear here when saved features are enabled.</p>
        <div className="coming-card"><Sparkles size={18}/><div><strong>Coming in a later release</strong><p>For now, keep your acknowledgement number safely and use the official portal to check application status.</p></div></div>
      </section>}

      {active === "admin" && <AdminPanel />}

      {active === "documents" && <section className="content-page empty-page">
        <div className="empty-icon"><FileCheck2 size={27}/></div><h1>{t.documents}</h1>
        <p className="page-subtitle">Get help understanding document requirements without sharing sensitive documents in chat.</p>
        <div className="coming-card"><LockKeyhole size={18}/><div><strong>Privacy-first document help</strong><p>Document checklists will be generated from verified official service instructions. Never upload identity documents unless a future secure workflow explicitly requires them.</p></div></div>
      </section>}

      <footer className="page-footer"><span>© 2026 Makkal Thunai</span><span><ShieldCheck size={13}/> Citizen-first · Privacy-focused · Independent assistance</span></footer>
    </main>
  </div>;
}

export default App;