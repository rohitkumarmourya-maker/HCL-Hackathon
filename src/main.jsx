import React, { useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity, AlertTriangle, ArrowDownToLine, ArrowRight, ArrowUpRight, Bot,
  Check, CheckCircle2, ChevronDown, ChevronRight, CircleHelp, Clock3, Code2,
  Command, Database, FileCode2, FileImage, FileText, FolderGit2, GitBranch,
  Github, Globe2, ImagePlus, Layers3, LayoutDashboard, LifeBuoy, LockKeyhole,
  LogOut, Menu, MessageSquare, MoreHorizontal, Network, Plus, Search, Send,
  Settings2, ShieldCheck, Sparkles, Upload, Workflow, X, Zap
} from "lucide-react";
import "./styles.css";

const initialRepo = {
  name: "paperless-ngx",
  url: "github.com/paperless-ngx/paperless-ngx",
  branch: "main",
  files: 1284,
  chunks: 8620,
  status: "Indexed"
};

const sampleMessages = [
  { role: "assistant", text: "Hi! I'm CodeSense. I've indexed **paperless-ngx** and I'm ready to help you explore its architecture, trace code paths, or investigate issues.", time: "10:42 AM" },
  { role: "user", text: "How does document ingestion work, from upload to storage?", time: "10:43 AM" },
  { role: "assistant", text: "Document ingestion follows a pipeline that receives the uploaded file, creates a document record, extracts content, and schedules processing tasks. Here's the high-level flow I found:", time: "10:43 AM", evidence: true }
];

const navItems = [
  { label: "Workspace", items: [{ name: "Overview", icon: LayoutDashboard }, { name: "AI Assistant", icon: MessageSquare }, { name: "Repositories", icon: FolderGit2 }] },
  { label: "Intelligence", items: [{ name: "Code analysis", icon: Code2 }, { name: "Multimodal explorer", icon: Layers3 }, { name: "Dependency graph", icon: Network }, { name: "Security review", icon: ShieldCheck }] },
  { label: "Quality", items: [{ name: "Test generation", icon: Workflow }, { name: "Evaluations", icon: Activity }] }
];

function App() {
  const [active, setActive] = useState("Overview");
  const [repo, setRepo] = useState(initialRepo);
  const [repoUrl, setRepoUrl] = useState("");
  const [showAdd, setShowAdd] = useState(false);
  const [messages, setMessages] = useState(sampleMessages);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState("");
  const [mobileNav, setMobileNav] = useState(false);
  const [selectedFile, setSelectedFile] = useState("documents/consumer.py");
  const fileRef = useRef(null);

  const notify = (msg) => { setToast(msg); window.setTimeout(() => setToast(""), 2800); };
  const title = active === "Overview" ? "Engineering intelligence, at your fingertips." : active;
  const subtitle = active === "Overview"
    ? "Understand your codebase. Investigate with confidence. Build better software."
    : `Explore ${active.toLowerCase()} for your connected repository.`;

  const sendMessage = (e) => {
    e?.preventDefault();
    if (!question.trim() || busy) return;
    const q = question.trim();
    setMessages(m => [...m, { role: "user", text: q, time: "Just now" }]);
    setQuestion("");
    setBusy(true);
    window.setTimeout(() => {
      setMessages(m => [...m, {
        role: "assistant",
        text: `I would investigate **${q}** by combining semantic retrieval, keyword search, and code-structure analysis. The connected backend can return a grounded explanation with exact source references.`,
        time: "Just now",
        evidence: true
      }]);
      setBusy(false);
    }, 950);
  };

  const addRepo = (e) => {
    e.preventDefault();
    if (!repoUrl.trim()) return;
    const clean = repoUrl.trim().replace(/^https?:\/\//, "").replace(/\/$/, "");
    const name = clean.split("/").slice(-1)[0].replace(/\.git$/, "");
    setRepo({ name, url: clean, branch: "main", files: 0, chunks: 0, status: "Queued" });
    setShowAdd(false);
    setRepoUrl("");
    notify("Repository added to the workspace. Connect the ingestion API to process it.");
  };

  const uploadZip = (e) => {
    const f = e.target.files?.[0];
    if (f) notify(`${f.name} selected. Connect POST /api/repository/ingest to upload it.`);
  };

  const renderPage = () => {
    if (active === "AI Assistant") return <Assistant messages={messages} question={question} setQuestion={setQuestion} sendMessage={sendMessage} busy={busy} selectedFile={selectedFile} setSelectedFile={setSelectedFile} />;
    if (active === "Repositories") return <Repositories repo={repo} onAdd={() => setShowAdd(true)} onUpload={() => fileRef.current?.click()} />;
    if (active === "Code analysis") return <Analysis />;
    if (active === "Multimodal explorer") return <Multimodal onUpload={() => fileRef.current?.click()} />;
    if (active === "Dependency graph") return <Dependencies />;
    if (active === "Security review") return <Security />;
    if (active === "Test generation") return <Tests />;
    if (active === "Evaluations") return <Evaluations />;
    return <Dashboard repo={repo} onAsk={() => setActive("AI Assistant")} onAdd={() => setShowAdd(true)} />;
  };

  return (
    <div className="app-shell">
      <input ref={fileRef} type="file" accept=".zip,.png,.jpg,.jpeg,.webp,.pdf" hidden onChange={uploadZip} />
      <aside className={`sidebar ${mobileNav ? "open" : ""}`}>
        <div className="brand">
          <div className="brand-mark"><span className="brand-c">C</span><span className="brand-spark">✦</span></div>
          <div><div className="brand-name">CodeSense<span>®</span></div><div className="brand-sub">ENGINEERING INTELLIGENCE</div></div>
          <button className="icon-btn close-nav" onClick={() => setMobileNav(false)}><X size={18}/></button>
        </div>
        <button className="workspace-switch">
          <div className="workspace-avatar">AC</div><div className="workspace-copy"><b>Acme workspace</b><small>Free workspace</small></div><ChevronDown size={15}/>
        </button>
        <div className="nav-scroll">
          {navItems.map(group => <div className="nav-group" key={group.label}>
            <div className="nav-label">{group.label}</div>
            {group.items.map(item => {
              const Icon = item.icon;
              return <button key={item.name} className={`nav-item ${active === item.name ? "active" : ""}`} onClick={() => { setActive(item.name); setMobileNav(false); }}>
                <Icon size={17}/><span>{item.name}</span>{item.name === "AI Assistant" && <span className="nav-new">NEW</span>}
              </button>;
            })}
          </div>)}
        </div>
        <div className="sidebar-bottom">
          <div className="usage-card"><div className="usage-top"><span>Workspace usage</span><span>24%</span></div><div className="usage-track"><span/></div><small>2.4 GB of 10 GB indexed</small></div>
          <button className="nav-item"><Settings2 size={17}/>Settings</button>
          <button className="nav-item"><LifeBuoy size={17}/>Help & support</button>
          <div className="profile-row"><div className="profile-avatar">DV</div><div className="profile-copy"><b>Devansh Verma</b><small>Developer</small></div><MoreHorizontal size={18}/></div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="top-left">
            <button className="icon-btn mobile-menu" onClick={() => setMobileNav(true)}><Menu size={20}/></button>
            <div className="breadcrumb"><span>Workspace</span><ChevronRight size={14}/><b>{active}</b></div>
          </div>
          <div className="top-actions">
            <div className="system-status"><span className="status-dot"/>All systems operational</div>
            <button className="icon-btn" title="Search" onClick={() => notify("Search can be connected to your repository index.")}><Search size={18}/></button>
            <button className="icon-btn" title="Help"><CircleHelp size={18}/></button>
            <div className="top-avatar">DV</div>
          </div>
        </header>

        <div className="page-content">
          <div className="page-heading">
            <div><div className="eyebrow"><span className="eyebrow-line"/>CODESENSE PLATFORM</div><h1>{title}</h1><p>{subtitle}</p></div>
            <div className="heading-actions"><button className="btn btn-secondary" onClick={() => setShowAdd(true)}><Plus size={16}/> Add repository</button><button className="btn btn-primary" onClick={() => setActive("AI Assistant")}><Sparkles size={16}/> Ask CodeSense</button></div>
          </div>
          {renderPage()}
          <footer className="footer"><span>© 2026 CodeSense. Built for developers, powered by intelligence.</span><span><span className="footer-dot"/> Prototype interface <span className="footer-sep">·</span> API integration required</span></footer>
        </div>
      </main>

      {showAdd && <div className="modal-backdrop" onMouseDown={e => e.target === e.currentTarget && setShowAdd(false)}>
        <div className="modal">
          <div className="modal-head"><div><div className="eyebrow">CONNECT SOURCE</div><h2>Add a repository</h2><p>Bring your codebase into CodeSense for AI-powered exploration.</p></div><button className="icon-btn" onClick={() => setShowAdd(false)}><X size={19}/></button></div>
          <form onSubmit={addRepo}>
            <label className="field-label">Public GitHub repository URL</label>
            <div className="input-wrap"><Github size={18}/><input autoFocus value={repoUrl} onChange={e => setRepoUrl(e.target.value)} placeholder="https://github.com/owner/repository" required/></div>
            <div className="modal-divider"><span>OR</span></div>
            <button type="button" className="upload-zone" onClick={() => fileRef.current?.click()}><Upload size={22}/><b>Upload repository ZIP</b><span>Choose a .zip archive from your computer</span></button>
            <div className="modal-note"><LockKeyhole size={14}/> Only use repositories you are permitted to access and analyse.</div>
            <div className="modal-actions"><button type="button" className="btn btn-secondary" onClick={() => setShowAdd(false)}>Cancel</button><button type="submit" className="btn btn-primary">Connect repository <ArrowRight size={16}/></button></div>
          </form>
        </div>
      </div>}
      {toast && <div className="toast"><CheckCircle2 size={17}/>{toast}</div>}
    </div>
  );
}

function Dashboard({ repo, onAsk, onAdd }) {
  return <>
    <section className="hero-panel">
      <div className="hero-copy"><div className="hero-tag"><Sparkles size={13}/> YOUR AI ENGINEERING PARTNER</div><h2>Make sense of<br/><em>every line of code.</em></h2><p>Ask complex questions, trace dependencies, and connect the dots across your entire software repository.</p><button className="hero-cta" onClick={onAsk}>Start exploring <ArrowRight size={17}/></button><div className="hero-trust"><span><Check size={13}/> Evidence-backed answers</span><span><Check size={13}/> Multimodal understanding</span></div></div>
      <div className="hero-visual"><div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="hero-core"><div className="core-icon"><Code2 size={34}/></div><span>CODE</span><b>INTELLIGENCE</b></div><div className="float-card float-card-top"><div className="float-icon blue"><GitBranch size={16}/></div><div><b>Dependency mapped</b><small>12 modules connected</small></div><CheckCircle2 className="float-check" size={16}/></div><div className="float-card float-card-bottom"><div className="float-icon purple"><Sparkles size={16}/></div><div><b>AI reasoning complete</b><small>Evidence found in 4 files</small></div><span className="float-live"/></div><div className="visual-node node-a"><FileCode2 size={17}/></div><div className="visual-node node-b"><Database size={17}/></div><div className="visual-node node-c"><Network size={17}/></div></div>
      <div className="hero-grid-pattern"/>
    </section>

    <div className="section-row"><div><h2 className="section-title">Workspace overview</h2><p className="section-subtitle">A snapshot of your engineering intelligence workspace.</p></div><button className="text-link" onClick={onAdd}>Manage repositories <ArrowUpRight size={15}/></button></div>
    <div className="metric-grid">
      <Metric icon={FolderGit2} label="Repositories" value="01" detail="1 connected workspace" tone="blue"/>
      <Metric icon={FileText} label="Files indexed" value={repo.files.toLocaleString()} detail="Across source & docs" tone="purple"/>
      <Metric icon={Layers3} label="Knowledge chunks" value={repo.chunks.toLocaleString()} detail="Ready for retrieval" tone="cyan"/>
      <Metric icon={Activity} label="System health" value="98.6%" detail="Retrieval availability" tone="green"/>
    </div>
    <div className="content-grid">
      <section className="panel repo-panel"><div className="panel-header"><div><h3>Connected repository</h3><p>Your active codebase</p></div><button className="dots-btn"><MoreHorizontal size={19}/></button></div><div className="repo-main"><div className="repo-icon"><Github size={23}/></div><div className="repo-info"><b>{repo.name}</b><span>{repo.url}</span></div><span className="pill pill-green"><span/> {repo.status}</span></div><div className="repo-meta"><span><GitBranch size={14}/>{repo.branch}</span><span><FileCode2 size={14}/>{repo.files.toLocaleString()} files</span><span><Clock3 size={14}/>Synced recently</span></div><div className="repo-progress"><div><span>Indexing completeness</span><b>{repo.status === "Indexed" ? "100%" : "Pending"}</b></div><div className="progress-track"><span style={{width: repo.status === "Indexed" ? "100%" : "8%"}}/></div></div><button className="panel-link">Explore repository <ArrowRight size={15}/></button></section>
      <section className="panel activity-panel"><div className="panel-header"><div><h3>Recent activity</h3><p>Latest workspace events</p></div><button className="dots-btn"><MoreHorizontal size={19}/></button></div><div className="activity-list"><ActivityItem icon={CheckCircle2} tone="green" title="Repository indexed successfully" detail={`${repo.name} · Source files and documentation`} time="Today, 10:42 AM"/><ActivityItem icon={MessageSquare} tone="blue" title="New AI conversation" detail="Document ingestion workflow analysis" time="Today, 10:18 AM"/><ActivityItem icon={ShieldCheck} tone="purple" title="Security scan completed" detail="No critical findings in sample report" time="Yesterday"/></div></section>
    </div>
    <section className="quick-start"><div className="quick-icon"><Zap size={21}/></div><div><b>Ready to dive into your codebase?</b><p>Ask CodeSense a question and get answers backed by your repository evidence.</p></div><button className="btn btn-primary" onClick={onAsk}>Start a conversation <ArrowRight size={16}/></button></section>
  </>;
}

function Metric({ icon: Icon, label, value, detail, tone }) { return <div className="metric-card"><div className={`metric-icon ${tone}`}><Icon size={19}/></div><div className="metric-label">{label}</div><div className="metric-value">{value}</div><div className="metric-detail">{detail}</div></div>; }
function ActivityItem({ icon: Icon, tone, title, detail, time }) { return <div className="activity-item"><div className={`activity-icon ${tone}`}><Icon size={16}/></div><div className="activity-copy"><b>{title}</b><span>{detail}</span><small>{time}</small></div></div>; }

function Assistant({ messages, question, setQuestion, sendMessage, busy, selectedFile, setSelectedFile }) {
  return <div className="assistant-layout">
    <section className="panel chat-panel"><div className="chat-top"><div className="chat-bot"><Bot size={19}/></div><div><b>CodeSense AI</b><span><i/> Connected to paperless-ngx</span></div><button className="chat-context">Repository context <ChevronDown size={14}/></button><button className="dots-btn"><MoreHorizontal size={19}/></button></div>
      <div className="chat-messages">{messages.map((m,i)=><div className={`message-row ${m.role}`} key={i}><div className={`message-avatar ${m.role}`}>{m.role === "assistant" ? <Sparkles size={15}/> : "DV"}</div><div className="message-content"><div className="message-meta"><b>{m.role === "assistant" ? "CodeSense" : "You"}</b><span>{m.time}</span></div><div className="bubble">{m.text.split("**").map((part,j)=>j%2 ? <b key={j}>{part}</b> : part)}{m.evidence && <div className="answer-flow"><div className="flow-step"><span className="flow-number">1</span><div><b>Upload endpoint</b><small>Receives the incoming document</small></div><code>documents/views.py</code></div><div className="flow-step"><span className="flow-number">2</span><div><b>Processing task</b><small>Extracts content asynchronously</small></div><code>documents/tasks.py</code></div><div className="flow-step"><span className="flow-number">3</span><div><b>Storage layer</b><small>Persists document metadata and file</small></div><code>documents/models.py</code></div></div>}</div></div></div>)}{busy && <div className="typing"><span/><span/><span/> CodeSense is investigating…</div>}</div>
      <div className="suggestion-row"><span>TRY ASKING</span>{["Explain the project architecture","Find API entry points","Identify key dependencies"].map(s=><button key={s} onClick={()=>setQuestion(s)}>{s}<ArrowUpRight size={12}/></button>)}</div>
      <form className="chat-composer" onSubmit={sendMessage}><button type="button" className="composer-plus"><Plus size={18}/></button><input value={question} onChange={e=>setQuestion(e.target.value)} placeholder="Ask anything about your codebase…" /><span className="composer-shortcut"><Command size={11}/> Enter</span><button className="send-btn" type="submit" disabled={!question.trim() || busy}><Send size={17}/></button></form><div className="chat-disclaimer">CodeSense can make mistakes. Verify important findings against source code.</div>
    </section>
    <aside className="panel evidence-panel"><div className="evidence-head"><div><h3>Evidence explorer</h3><p>Sources supporting the answer</p></div><span className="pill pill-blue">3 sources</span></div><div className="evidence-score"><div className="score-ring"><b>94</b><small>/100</small></div><div><b>High relevance</b><span>Evidence confidence score</span></div></div><div className="evidence-section-title">RETRIEVED SOURCES</div>{[["documents/consumer.py","Python source","Lines 42–86","consumer.py"],["documents/tasks.py","Python source","Lines 18–54","tasks.py"],["documents/models.py","Python source","Lines 10–38","models.py"]].map((f,i)=><button className={`source-card ${selectedFile===f[0]?"selected":""}`} key={f[0]} onClick={()=>setSelectedFile(f[0])}><div className="source-file-icon"><FileCode2 size={16}/></div><div><b>{f[0]}</b><span>{f[1]} · {f[2]}</span></div><ChevronRight size={16}/></button>)}<div className="code-preview"><div className="code-preview-head"><span>{selectedFile.split("/").pop()}</span><span>PYTHON</span></div><pre><code><span className="code-purple">def</span> <span className="code-blue">process_document</span>(document):{"\n"}  <span className="code-muted"># Extract and process content</span>{"\n"}  task = <span className="code-yellow">DocumentTask</span>(document){"\n"}  task.enqueue(){"\n"}  <span className="code-purple">return</span> task.status</code></pre></div><button className="view-source">View all evidence <ArrowRight size={14}/></button></aside>
  </div>;
}

function Repositories({ repo, onAdd, onUpload }) { return <><div className="toolbar"><div className="search-field"><Search size={17}/><input placeholder="Search repositories…"/></div><div className="toolbar-actions"><button className="btn btn-secondary" onClick={onUpload}><Upload size={16}/> Upload ZIP</button><button className="btn btn-primary" onClick={onAdd}><Plus size={16}/> Connect repository</button></div></div><section className="panel table-panel"><div className="panel-header"><div><h3>Your repositories</h3><p>Manage codebases connected to your workspace.</p></div><span className="pill pill-blue">1 repository</span></div><div className="repo-table"><div className="table-row table-head"><span>REPOSITORY</span><span>BRANCH</span><span>FILES</span><span>STATUS</span><span>LAST SYNC</span></div><div className="table-row"><span className="table-repo"><div className="repo-icon small"><Github size={17}/></div><span><b>{repo.name}</b><small>{repo.url}</small></span></span><span><GitBranch size={13}/> {repo.branch}</span><span>{repo.files.toLocaleString()}</span><span><span className="pill pill-green"><span/> {repo.status}</span></span><span>Just now</span></div></div></section><div className="empty-hint"><FolderGit2 size={22}/><b>One codebase. A whole lot of clarity.</b><p>Connect more repositories to explore and compare your software systems.</p></div></>; }

function Analysis() { return <div className="feature-grid"><section className="panel feature-main"><div className="feature-kicker"><Code2 size={16}/> CODE INTELLIGENCE</div><h2>Understand how your code works.</h2><p>Trace execution paths, inspect functions, and discover relationships across modules with AI-assisted code analysis.</p><div className="analysis-input"><Search size={17}/><input placeholder="Search a function, class, API, or describe a flow…"/><button className="btn btn-primary">Analyse <ArrowRight size={15}/></button></div><div className="sample-code-list"><div className="evidence-section-title">SUGGESTED INVESTIGATIONS</div>{["Trace the user authentication flow","Map document upload to storage","Find all callers of process_document"].map((x,i)=><div className="investigation-row"><div className="investigation-icon"><Code2 size={16}/></div><span>{x}</span><ArrowUpRight size={15}/></div>)}</div></section><section className="panel side-info"><div className="metric-icon purple"><Network size={19}/></div><h3>Code-aware retrieval</h3><p>Go beyond plain text search. Use symbols, imports, call relationships, and source locations to retrieve relevant code.</p><div className="mini-stat"><b>AST</b><span>Syntax-aware parsing</span></div><div className="mini-stat"><b>BM25</b><span>Keyword retrieval</span></div><div className="mini-stat"><b>Vector</b><span>Semantic retrieval</span></div></section></div>; }

function Multimodal({ onUpload }) { return <><section className="panel multimodal-hero"><div><div className="feature-kicker"><Layers3 size={16}/> MULTIMODAL INTELLIGENCE</div><h2>Connect what you see<br/>with what your code does.</h2><p>Bring diagrams, screenshots, PDFs, and technical documents into the same conversation as your source code.</p><button className="btn btn-primary" onClick={onUpload}><ImagePlus size={16}/> Add visual artefact</button></div><div className="multi-illustration"><div className="multi-doc"><Workflow size={42}/><span>Architecture diagram</span></div><div className="multi-link"><span/><span/><span/></div><div className="multi-code"><Code2 size={42}/><span>Source code</span></div><div className="multi-ai"><Sparkles size={20}/></div></div></section><div className="section-row"><div><h2 className="section-title">Supported artefacts</h2><p className="section-subtitle">Extract context from different engineering sources.</p></div></div><div className="metric-grid artefact-grid">{[[FileImage,"Diagrams & screenshots","PNG, JPG, SVG, WEBP","blue"],[FileText,"Technical documents","PDF, MD, TXT, RST","purple"],[FileCode2,"API specifications","JSON, YAML, OpenAPI","cyan"],[Activity,"Logs & test reports","LOG, XML, HTML, JSON","green"]].map(([I,t,d,c])=><div className="metric-card artefact-card"><div className={`metric-icon ${c}`}><I size={19}/></div><b>{t}</b><span>{d}</span></div>)}</div></>; }

function Dependencies() { return <div className="feature-grid"><section className="panel graph-panel"><div className="panel-header"><div><h3>Dependency map</h3><p>Illustrative module relationships for the active repository</p></div><span className="pill pill-blue">12 modules</span></div><div className="graph-canvas"><div className="graph-lines"><svg viewBox="0 0 700 350"><path d="M350 55 L170 145 M350 55 L520 145 M170 145 L100 260 M170 145 L270 260 M520 145 L430 260 M520 145 L610 260 M270 260 L350 315" /><path d="M350 55 L350 315" className="dash-line"/></svg></div><div className="graph-node root"><Code2 size={17}/> core</div><div className="graph-node n1"><FileCode2 size={16}/> api</div><div className="graph-node n2"><Database size={16}/> models</div><div className="graph-node n3"><Workflow size={16}/> tasks</div><div className="graph-node n4"><FileText size={16}/> storage</div><div className="graph-node n5"><ShieldCheck size={16}/> auth</div><div className="graph-node n6"><Activity size={16}/> signals</div></div><div className="graph-legend"><span><i className="legend-blue"/>Direct dependency</span><span><i className="legend-dash"/>Indirect relationship</span></div></section><section className="panel side-info"><div className="metric-icon blue"><Network size={19}/></div><h3>Change impact analysis</h3><p>Select a module to understand its upstream and downstream dependencies before making changes.</p><button className="btn btn-secondary full-btn">Explore impact <ArrowRight size={15}/></button></section></div>; }

function Security() { return <><div className="security-banner"><div className="security-shield"><ShieldCheck size={25}/></div><div><b>Security review workspace</b><p>Identify potentially unsafe patterns and inspect findings with source-level evidence.</p></div><button className="btn btn-primary">Run security review <ArrowRight size={15}/></button></div><div className="metric-grid"><Metric icon={ShieldCheck} label="Critical findings" value="00" detail="No critical sample findings" tone="green"/><Metric icon={AlertTriangle} label="Warnings" value="03" detail="Requires developer review" tone="purple"/><Metric icon={CheckCircle2} label="Files reviewed" value="128" detail="Illustrative scan data" tone="blue"/><Metric icon={Clock3} label="Last scan" value="—" detail="Connect analysis API" tone="cyan"/></div><section className="panel table-panel"><div className="panel-header"><div><h3>Review queue</h3><p>Illustrative findings — replace with backend analysis results.</p></div></div>{["Review input validation at API boundaries","Check secrets and environment handling","Inspect unsafe file-processing patterns"].map((t,i)=><div className="finding-row"><div className="finding-warning"><AlertTriangle size={17}/></div><div><b>{t}</b><span>{["Potential input validation gap","Configuration review","File handling review"][i]}</span></div><span className="pill pill-amber">Review</span><ChevronRight size={16}/></div>)}</section></>; }

function Tests() { return <div className="feature-grid"><section className="panel feature-main"><div className="feature-kicker"><Workflow size={16}/> TEST GENERATION</div><h2>Build confidence before you ship.</h2><p>Select a function or module and generate suggested unit tests based on its behaviour, dependencies, and edge cases.</p><label className="field-label">Target function or file</label><div className="analysis-input"><FileCode2 size={17}/><input placeholder="e.g. documents/consumer.py::process_document"/><button className="btn btn-primary" onClick={()=>alert("Connect this action to POST /api/generate-tests.")}>Generate tests <Sparkles size={15}/></button></div><div className="test-preview"><div className="test-preview-head"><span>TEST PREVIEW</span><span className="pill pill-blue">Illustrative</span></div><pre>{`def test_process_document_success():\n    # Arrange: create a valid document\n    # Act: process the document\n    # Assert: verify expected status\n    assert result.status == "completed"\n\n\ndef test_process_document_invalid_input():\n    # Verify invalid input is handled safely\n    assert result.error is not None`}</pre></div><div className="inline-warning"><AlertTriangle size={15}/> Generated tests are suggestions. Review them before execution.</div></section><section className="panel side-info"><div className="metric-icon green"><CheckCircle2 size={19}/></div><h3>Test smarter</h3><p>Generate tests that reflect the actual implementation rather than generic boilerplate.</p><div className="mini-stat"><b>01</b><span>Understand target behaviour</span></div><div className="mini-stat"><b>02</b><span>Identify edge cases</span></div><div className="mini-stat"><b>03</b><span>Generate reviewable tests</span></div></section></div>; }

function Evaluations() { return <><div className="section-row"><div><h2 className="section-title">Evaluation centre</h2><p className="section-subtitle">Measure retrieval quality, answer grounding, and system robustness.</p></div><button className="btn btn-primary" onClick={()=>alert("Connect this action to your evaluation runner.")}><Activity size={16}/> Run evaluation</button></div><div className="metric-grid"><Metric icon={CheckCircle2} label="Test questions" value="15" detail="Minimum required coverage" tone="blue"/><Metric icon={TargetIcon} label="Groundedness" value="—" detail="Awaiting evaluation run" tone="green"/><Metric icon={Search} label="Retrieval quality" value="—" detail="Recall@K / MRR" tone="purple"/><Metric icon={ShieldCheck} label="Robustness" value="—" detail="Security & abstention tests" tone="cyan"/></div><section className="panel table-panel"><div className="panel-header"><div><h3>Evaluation coverage</h3><p>Required test categories from the project brief.</p></div></div>{[["Code understanding and retrieval","Functions, classes, APIs, modules"],["Cross-file dependency analysis","Questions requiring multiple files"],["Multimodal reasoning","At least 3 visual + code questions"],["Log-based investigation","Logs or test output with source"],["Security and prompt injection","Unsafe patterns and untrusted content"],["Insufficient evidence","Correct abstention when evidence is missing"]].map((r,i)=><div className="coverage-row"><div className="coverage-check"><Check size={14}/></div><div><b>{r[0]}</b><span>{r[1]}</span></div><span className="coverage-pending">Not run</span></div>)}</section></>; }
function TargetIcon(props) { return <Zap {...props}/>; }

createRoot(document.getElementById("root")).render(<App/>);
