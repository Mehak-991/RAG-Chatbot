// React 18 Application for LangChain Enterprise AI Workspace (Continuous Scrolling Layout)

const { useState, useEffect, useRef } = React;

function App() {
    // Auth & User State
    const [token, setToken] = useState(localStorage.getItem("token") || "");
    const [user, setUser] = useState(JSON.parse(localStorage.getItem("user") || "null"));
    const [showAuthModal, setShowAuthModal] = useState(false);
    const [authTab, setAuthTab] = useState("login"); // 'login' | 'register'
    const [usernameInput, setUsernameInput] = useState("");
    const [passwordInput, setPasswordInput] = useState("");
    const [authError, setAuthError] = useState("");

    // Active Dashboard Tab ('Overview' | 'Analysis' | 'Suggestions' | 'History' | 'Settings')
    const [activeDashboardTab, setActiveDashboardTab] = useState("Overview");

    // Documents State
    const [documents, setDocuments] = useState([]);
    const [uploading, setUploading] = useState(false);
    const [uploadProgress, setUploadProgress] = useState(0);

    // Chat State
    const [messages, setMessages] = useState([]);
    const [inputMessage, setInputMessage] = useState("");
    const [loading, setLoading] = useState(false);
    const [sessionId, setSessionId] = useState("session_" + Math.random().toString(36).substr(2, 9));

    // System Status Diagnostics
    const [systemStatus, setSystemStatus] = useState({
        indexed_documents: 0,
        total_chunks: 0,
        memory_engine: "In-Memory Session Engine",
        vector_store: "FAISS / Cosine Multi-User Vector Index"
    });

    const messagesEndRef = useRef(null);
    const fileInputRef = useRef(null);
    const heroUploadRef = useRef(null);

    // Section Refs for Smooth Scrolling
    const heroRef = useRef(null);
    const dashboardRef = useRef(null);
    const featuresRef = useRef(null);
    const footerRef = useRef(null);

    useEffect(() => {
        fetchSystemStatus();
        fetchDocuments();
    }, [token]);

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages, loading]);

    const getHeaders = () => {
        const headers = { "Content-Type": "application/json" };
        if (token) {
            headers["Authorization"] = `Bearer ${token}`;
        }
        return headers;
    };

    const fetchSystemStatus = async () => {
        try {
            const res = await fetch("/api/system/status", { headers: getHeaders() });
            if (res.ok) {
                const data = await res.json();
                setSystemStatus(data);
                if (data.username && !user) {
                    setUser({ user_id: data.user_id, username: data.username });
                }
            }
        } catch (e) {
            console.error("Failed to fetch system status:", e);
        }
    };

    const fetchDocuments = async () => {
        try {
            const res = await fetch("/api/documents", { headers: getHeaders() });
            if (res.ok) {
                const data = await res.json();
                setDocuments(data.documents || []);
            }
        } catch (e) {
            console.error("Failed to fetch document list:", e);
        }
    };

    const handleAuthSubmit = async (e) => {
        e.preventDefault();
        setAuthError("");
        const endpoint = authTab === "login" ? "/api/auth/login" : "/api/auth/register";
        
        try {
            const res = await fetch(endpoint, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ username: usernameInput, password: passwordInput })
            });

            const data = await res.json();
            if (!res.ok) {
                throw new Error(data.detail || "Authentication failed.");
            }

            const userData = data.data;
            setToken(userData.token);
            setUser({ user_id: userData.user_id, username: userData.username });
            localStorage.setItem("token", userData.token);
            localStorage.setItem("user", JSON.stringify({ user_id: userData.user_id, username: userData.username }));
            
            setShowAuthModal(false);
            setUsernameInput("");
            setPasswordInput("");
            fetchDocuments();
            fetchSystemStatus();
        } catch (err) {
            setAuthError(err.message);
        }
    };

    const handleLogout = () => {
        setToken("");
        setUser(null);
        localStorage.removeItem("token");
        localStorage.removeItem("user");
        fetchDocuments();
        fetchSystemStatus();
    };

    const handleFileUpload = async (file) => {
        if (!file) return;
        setUploading(true);
        setUploadProgress(30);

        const formData = new FormData();
        formData.append("file", file);

        try {
            const headers = {};
            if (token) headers["Authorization"] = `Bearer ${token}`;

            setUploadProgress(60);
            const res = await fetch("/api/upload", {
                method: "POST",
                headers,
                body: formData
            });

            setUploadProgress(90);
            const data = await res.json();
            
            if (!res.ok) {
                throw new Error(data.detail || "Upload failed.");
            }

            setUploadProgress(100);
            setTimeout(() => {
                setUploading(false);
                setUploadProgress(0);
            }, 500);

            fetchDocuments();
            fetchSystemStatus();
        } catch (err) {
            alert(`File Upload Error: ${err.message}`);
            setUploading(false);
            setUploadProgress(0);
        }
    };

    const handleDeleteDoc = async (fileId) => {
        try {
            const res = await fetch(`/api/documents/${fileId}`, {
                method: "DELETE",
                headers: getHeaders()
            });

            if (res.ok) {
                fetchDocuments();
                fetchSystemStatus();
            }
        } catch (e) {
            console.error("Delete document error:", e);
        }
    };

    const handleSendMessage = async (e) => {
        if (e) e.preventDefault();
        const text = inputMessage.trim();
        if (!text || loading) return;

        const userMsg = { role: "user", content: text };
        setMessages((prev) => [...prev, userMsg]);
        setInputMessage("");
        setLoading(true);

        try {
            const res = await fetch("/api/chat", {
                method: "POST",
                headers: getHeaders(),
                body: JSON.stringify({
                    message: text,
                    session_id: sessionId,
                    history: messages.map(m => ({ role: m.role, content: m.content }))
                })
            });

            if (!res.ok) {
                const errData = await res.json();
                throw new Error(errData.detail || "Server response error.");
            }

            const data = await res.json();
            const botMsg = {
                role: "assistant",
                content: data.reply,
                citations: data.citations || [],
                provider: data.provider
            };
            setMessages((prev) => [...prev, botMsg]);
        } catch (err) {
            setMessages((prev) => [
                ...prev,
                { role: "assistant", content: `❌ Error: ${err.message}` }
            ]);
        } finally {
            setLoading(false);
        }
    };

    const handleClearChat = async () => {
        try {
            await fetch(`/api/chat/clear?session_id=${sessionId}`, {
                method: "POST",
                headers: getHeaders()
            });
        } catch (e) {}
        setMessages([]);
    };

    const scrollToSection = (ref) => {
        ref.current?.scrollIntoView({ behavior: "smooth" });
    };

    const totalChunks = documents.reduce((sum, d) => sum + (d.chunks || 0), 0);
    const calculatedScore = Math.min(98, 65 + documents.length * 5 + (totalChunks > 0 ? 10 : 0));

    return (
        <div className="app-wrapper">
            {/* Top Navigation Bar */}
            <header className="top-navbar">
                <div className="brand-logo" onClick={() => scrollToSection(heroRef)}>
                    <div className="brand-icon">
                        <i className="fa-solid fa-brain"></i>
                    </div>
                    <div className="brand-title">
                        LangChain <span>AI</span>
                    </div>
                </div>

                <nav className="nav-links">
                    <button className="nav-item" onClick={() => scrollToSection(heroRef)}>
                        <i className="fa-solid fa-house"></i> Home
                    </button>
                    <button className="nav-item" onClick={() => { scrollToSection(dashboardRef); setActiveDashboardTab("Overview"); }}>
                        <i className="fa-solid fa-folder-open"></i> Docs
                    </button>
                    <button className="nav-item" onClick={() => { scrollToSection(dashboardRef); setActiveDashboardTab("Suggestions"); }}>
                        <i className="fa-solid fa-comments"></i> Chatbot
                    </button>
                    <button className="nav-item" onClick={() => scrollToSection(featuresRef)}>
                        <i className="fa-solid fa-wand-magic-sparkles"></i> Capabilities
                    </button>
                    <button className="nav-item" onClick={() => { scrollToSection(dashboardRef); setActiveDashboardTab("Settings"); }}>
                        <i className="fa-solid fa-sliders"></i> System Status
                    </button>
                    <button className="nav-item" onClick={() => scrollToSection(footerRef)}>
                        <i className="fa-regular fa-circle-question"></i> About
                    </button>
                </nav>

                <div className="user-profile-pill" onClick={() => setShowAuthModal(true)}>
                    <div className="user-status-dot"></div>
                    <i className="fa-solid fa-user-check" style={{ color: "#10b981", fontSize: "14px" }}></i>
                    <span className="user-name">{user ? user.username : "Guest"}</span>
                </div>
            </header>

            {/* SECTION 1: HERO BANNER (Matching Screenshot 1) */}
            <section className="hero-section" ref={heroRef}>
                <div className="hero-badge">
                    <i className="fa-solid fa-wand-magic-sparkles"></i> Enterprise LangChain RAG & AI Suite
                </div>
                <h1 className="hero-title">
                    Enterprise AI Assistant <br />
                    with <span className="highlight">LangChain RAG</span>
                </h1>
                <p className="hero-subtitle">
                    Boost your document analysis, extract key insights with exact source citations, and ask complex questions using Hybrid Search & OCR parsing.
                </p>
                <div className="hero-actions">
                    <button className="btn-emerald" onClick={() => { scrollToSection(dashboardRef); fileInputRef.current?.click(); }}>
                        Start Optimizing <i className="fa-solid fa-arrow-right"></i>
                    </button>
                    <button className="btn-dark" onClick={() => scrollToSection(featuresRef)}>
                        Learn More
                    </button>
                </div>
            </section>

            {/* SECTION 2: INTERACTIVE DASHBOARD CONTAINER (Matching Screenshot 2) */}
            <div className="dashboard-container" ref={dashboardRef}>
                <div className="dashboard-header">
                    <div className="dashboard-tabs">
                        {["Overview", "Analysis", "Suggestions", "History", "Settings"].map((tab) => (
                            <button 
                                key={tab} 
                                className={`tab-btn ${activeDashboardTab === tab ? "active" : ""}`}
                                onClick={() => setActiveDashboardTab(tab)}
                            >
                                {tab}
                            </button>
                        ))}
                    </div>

                    <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
                        <button className="tab-btn" onClick={handleClearChat} title="Clear Session Memory">
                            <i className="fa-solid fa-rotate-right"></i> Reset Memory
                        </button>
                    </div>
                </div>

                <div className="dashboard-grid">
                    {/* Left Panel: Metrics & Upload Knowledge Store */}
                    <aside className="left-panel">
                        {/* Vector Index / ATS Score Card */}
                        <div className="metric-card">
                            <div className="metric-header">
                                <span className="metric-title">Document Index Score</span>
                                <i className="fa-solid fa-chart-pie" style={{ color: "#10b981" }}></i>
                            </div>
                            <div className="metric-value">
                                {calculatedScore}%
                            </div>
                            <div className="metric-progress">
                                <div className="metric-progress-fill" style={{ width: `${calculatedScore}%` }}></div>
                            </div>
                            
                            <div className="sub-metrics-grid">
                                <div className="sub-metric-row">
                                    <span className="sub-metric-name">Indexed Documents</span>
                                    <span className="sub-metric-num">{documents.length}</span>
                                </div>
                                <div className="sub-metric-row">
                                    <span className="sub-metric-name">Total Vector Chunks</span>
                                    <span className="sub-metric-num">{totalChunks}</span>
                                </div>
                            </div>
                        </div>

                        {/* Breakdown Progress Bars (Matching Screenshot 2) */}
                        <div className="breakdown-section">
                            <div className="breakdown-item">
                                <div className="breakdown-label">
                                    <span>Dense Vector Search</span>
                                    <span style={{ fontWeight: "700", color: "#10b981" }}>85%</span>
                                </div>
                                <div className="breakdown-bar">
                                    <div className="breakdown-fill" style={{ width: "85%" }}></div>
                                </div>
                            </div>

                            <div className="breakdown-item">
                                <div className="breakdown-label">
                                    <span>Sparse Keyword Match</span>
                                    <span style={{ fontWeight: "700", color: "#10b981" }}>70%</span>
                                </div>
                                <div className="breakdown-bar">
                                    <div className="breakdown-fill" style={{ width: "70%" }}></div>
                                </div>
                            </div>

                            <div className="breakdown-item">
                                <div className="breakdown-label">
                                    <span>Citation Grounding</span>
                                    <span style={{ fontWeight: "700", color: "#10b981" }}>62%</span>
                                </div>
                                <div className="breakdown-bar">
                                    <div className="breakdown-fill" style={{ width: "62%" }}></div>
                                </div>
                            </div>
                        </div>

                        {/* File Upload Dropzone */}
                        <div 
                            className="upload-box"
                            onClick={() => fileInputRef.current?.click()}
                            onDragOver={(e) => e.preventDefault()}
                            onDrop={(e) => {
                                e.preventDefault();
                                if (e.dataTransfer.files?.[0]) handleFileUpload(e.dataTransfer.files[0]);
                            }}
                        >
                            <i className="fa-solid fa-cloud-arrow-up"></i>
                            <h4>Upload PDF, DOCX, or Image</h4>
                            <p>Supports OCR for scanned files</p>
                            <input 
                                type="file" 
                                ref={fileInputRef} 
                                style={{ display: "none" }}
                                accept=".pdf,.docx,.doc,.txt,.png,.jpg,.jpeg"
                                onChange={(e) => e.target.files?.[0] && handleFileUpload(e.target.files[0])}
                            />
                        </div>

                        {uploading && (
                            <div className="metric-progress" style={{ height: "6px" }}>
                                <div className="metric-progress-fill" style={{ width: `${uploadProgress}%` }}></div>
                            </div>
                        )}

                        {/* Knowledge Document List */}
                        <div>
                            <div className="documents-section-title" style={{ marginBottom: "10px" }}>
                                <span>Uploaded Knowledge ({documents.length})</span>
                                <i className="fa-solid fa-book"></i>
                            </div>

                            <div className="doc-list-scroll">
                                {documents.length === 0 ? (
                                    <div style={{ fontSize: "11px", color: "var(--text-muted)", textAlign: "center", padding: "14px" }}>
                                        No files uploaded. Drop a PDF above.
                                    </div>
                                ) : (
                                    documents.map((doc) => (
                                        <div key={doc.file_id} className="doc-card-item">
                                            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                                                <i className={doc.filename.endsWith(".pdf") ? "fa-solid fa-file-pdf" : "fa-solid fa-file-word"} style={{ color: "#10b981" }}></i>
                                                <div>
                                                    <div className="doc-card-name">{doc.filename}</div>
                                                    <div style={{ fontSize: "10px", color: "var(--text-muted)" }}>{doc.chunks} chunks</div>
                                                </div>
                                            </div>
                                            <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                                                {doc.ocr_applied && <span className="badge-ocr">OCR</span>}
                                                <button className="btn-del-file" onClick={() => handleDeleteDoc(doc.file_id)} title="Delete file">
                                                    <i className="fa-solid fa-trash"></i>
                                                </button>
                                            </div>
                                        </div>
                                    ))
                                )}
                            </div>
                        </div>
                    </aside>

                    {/* Right Panel: LangChain AI Interactive Workspace */}
                    <main className="right-panel">
                        <div className="chat-messages-area">
                            {messages.length === 0 ? (
                                <div className="chat-welcome">
                                    <div className="welcome-icon-box">
                                        <i className="fa-solid fa-robot"></i>
                                    </div>
                                    <h3>Welcome to LangChain AI Assistant</h3>
                                    <p>Ask any question about your uploaded PDF documents, extract key insights, or query your vector store with exact source citations.</p>

                                    <div className="suggestion-pills">
                                        <div className="suggestion-pill" onClick={() => setInputMessage("Summarize the key insights from my uploaded documents.")}>
                                            <i className="fa-solid fa-file-contract"></i>
                                            <h5>Summarize Document</h5>
                                            <span>Extract core bullet points</span>
                                        </div>
                                        <div className="suggestion-pill" onClick={() => setInputMessage("Explain how Hybrid Search combines FAISS dense vectors and BM25 keywords.")}>
                                            <i className="fa-solid fa-magnifying-glass"></i>
                                            <h5>Hybrid Search</h5>
                                            <span>Dense + Sparse retrieval details</span>
                                        </div>
                                        <div className="suggestion-pill" onClick={() => setInputMessage("What document formats and OCR settings are supported?")}>
                                            <i className="fa-solid fa-eye"></i>
                                            <h5>Supported Formats</h5>
                                            <span>PDF, DOCX, Scanned OCR</span>
                                        </div>
                                    </div>
                                </div>
                            ) : (
                                messages.map((msg, index) => (
                                    <div key={index} className={`msg-row ${msg.role === "user" ? "user" : "bot"}`}>
                                        <div className="msg-avatar">
                                            {msg.role === "user" ? <i className="fa-solid fa-user"></i> : <i className="fa-solid fa-robot"></i>}
                                        </div>
                                        <div className="msg-bubble">
                                            <div style={{ whiteSpace: "pre-wrap" }}>{msg.content}</div>

                                            {/* Structured Citations Display */}
                                            {msg.citations && msg.citations.length > 0 && (
                                                <div className="citations-wrapper">
                                                    <div className="citations-header-title">
                                                        <i className="fa-solid fa-quote-left"></i> Source Citations ({msg.citations.length})
                                                    </div>
                                                    {msg.citations.map((cite) => (
                                                        <div key={cite.citation_id} className="citation-item">
                                                            <div className="citation-meta">
                                                                <span>[{cite.citation_id}] {cite.source} (Page {cite.page})</span>
                                                                <span style={{ color: "var(--accent-emerald)" }}>Relevance: {cite.score}</span>
                                                            </div>
                                                            <div className="citation-snippet">"{cite.content}"</div>
                                                        </div>
                                                    ))}
                                                </div>
                                            )}
                                        </div>
                                    </div>
                                ))
                            )}

                            {loading && (
                                <div className="msg-row bot">
                                    <div className="msg-avatar">
                                        <i className="fa-solid fa-robot"></i>
                                    </div>
                                    <div className="msg-bubble">
                                        <div className="typing-dots">
                                            <div className="typing-dot"></div>
                                            <div className="typing-dot"></div>
                                            <div className="typing-dot"></div>
                                        </div>
                                    </div>
                                </div>
                            )}
                            <div ref={messagesEndRef} />
                        </div>

                        {/* Input Bar */}
                        <div className="chat-input-bar">
                            <form onSubmit={handleSendMessage}>
                                <div className="input-box-wrapper">
                                    <textarea 
                                        className="chat-textarea"
                                        placeholder="Ask a question about your uploaded documents or general topics..."
                                        value={inputMessage}
                                        onChange={(e) => setInputMessage(e.target.value)}
                                        onKeyDown={(e) => {
                                            if (e.key === "Enter" && !e.shiftKey) {
                                                e.preventDefault();
                                                handleSendMessage();
                                            }
                                        }}
                                        rows={1}
                                    />
                                    <button type="submit" className="send-action-btn" disabled={loading}>
                                        <i className="fa-solid fa-paper-plane"></i>
                                    </button>
                                </div>
                            </form>
                            <div style={{ fontSize: "11px", color: "var(--text-muted)", marginTop: "6px", textAlign: "center" }}>
                                Press <kbd style={{ background: "rgba(255,255,255,0.1)", padding: "1px 4px", borderRadius: "3px" }}>Enter</kbd> to send, <kbd style={{ background: "rgba(255,255,255,0.1)", padding: "1px 4px", borderRadius: "3px" }}>Shift + Enter</kbd> for line break.
                            </div>
                        </div>
                    </main>
                </div>
            </div>

            {/* SECTION 3: "EVERYTHING YOU NEED TO SUCCEED" CAROUSEL GRID (Matching Screenshot 3) */}
            <section className="features-section" ref={featuresRef}>
                <h2 className="features-title">Everything You Need to Succeed</h2>
                <p className="features-subtitle">
                    A comprehensive suite of AI-powered tools designed to accelerate your document intelligence and analysis — all in one place.
                </p>

                <div className="features-grid">
                    {/* Card 1 */}
                    <div className="feature-card">
                        <div className="feature-icon-box">
                            <i className="fa-solid fa-robot"></i>
                        </div>
                        <h4 className="feature-card-title">AI RAG Assistant</h4>
                        <p className="feature-card-desc">
                            Get instant answers from your uploaded documents with 24/7 AI accuracy and hybrid vector search.
                        </p>
                        <div className="feature-card-badge">24/7 available</div>
                        <div className="feature-card-link" onClick={() => scrollToSection(dashboardRef)}>
                            Get Started <i className="fa-solid fa-arrow-right"></i>
                        </div>
                    </div>

                    {/* Card 2 (Highlighted) */}
                    <div className="feature-card highlighted">
                        <div className="feature-icon-box">
                            <i className="fa-solid fa-file-contract"></i>
                        </div>
                        <h4 className="feature-card-title">Document Summarizer</h4>
                        <p className="feature-card-desc">
                            Extract key insights, bullet points, and summaries from any document, article, or PDF in seconds.
                        </p>
                        <div className="feature-card-badge">10k+ docs processed</div>
                        <div className="feature-card-link" onClick={() => { scrollToSection(dashboardRef); setInputMessage("Summarize the key insights from my uploaded documents."); }}>
                            Get Started <i className="fa-solid fa-arrow-right"></i>
                        </div>
                    </div>

                    {/* Card 3 */}
                    <div className="feature-card">
                        <div className="feature-icon-box">
                            <i className="fa-solid fa-magnifying-glass"></i>
                        </div>
                        <h4 className="feature-card-title">Hybrid Search Engine</h4>
                        <p className="feature-card-desc">
                            Combines FAISS dense vector embeddings with BM25 keyword matching for pinpoint retrieval precision.
                        </p>
                        <div className="feature-card-badge">FAISS + BM25</div>
                        <div className="feature-card-link" onClick={() => scrollToSection(dashboardRef)}>
                            Get Started <i className="fa-solid fa-arrow-right"></i>
                        </div>
                    </div>

                    {/* Card 4 */}
                    <div className="feature-card">
                        <div className="feature-icon-box">
                            <i className="fa-solid fa-eye"></i>
                        </div>
                        <h4 className="feature-card-title">OCR Document Parser</h4>
                        <p className="feature-card-desc">
                            Parse PDF, DOCX, TXT, and scanned image files automatically with intelligent OCR text layer fallback.
                        </p>
                        <div className="feature-card-badge">OCR Engine</div>
                        <div className="feature-card-link" onClick={() => scrollToSection(dashboardRef)}>
                            Get Started <i className="fa-solid fa-arrow-right"></i>
                        </div>
                    </div>

                    {/* Card 5 */}
                    <div className="feature-card">
                        <div className="feature-icon-box">
                            <i className="fa-solid fa-quote-left"></i>
                        </div>
                        <h4 className="feature-card-title">Structured Citations</h4>
                        <p className="feature-card-desc">
                            Every AI response is grounded with exact source citations, page numbers, and relevance confidence scores.
                        </p>
                        <div className="feature-card-badge">Exact Citations</div>
                        <div className="feature-card-link" onClick={() => scrollToSection(dashboardRef)}>
                            Get Started <i className="fa-solid fa-arrow-right"></i>
                        </div>
                    </div>
                </div>
            </section>

            {/* SECTION 4: FOOTER BAR (Matching Screenshot 4) */}
            <footer className="footer-bar" ref={footerRef}>
                <div className="footer-brand">
                    <div className="brand-icon" style={{ width: "28px", height: "28px", fontSize: "14px" }}>
                        <i className="fa-solid fa-brain"></i>
                    </div>
                    <div className="brand-title" style={{ fontSize: "16px" }}>
                        LangChain <span>AI</span>
                    </div>
                </div>

                <div className="footer-nav">
                    <a onClick={() => scrollToSection(heroRef)}>Home</a>
                    <a onClick={() => scrollToSection(dashboardRef)}>Docs</a>
                    <a onClick={() => scrollToSection(dashboardRef)}>Chatbot</a>
                    <a onClick={() => scrollToSection(featuresRef)}>Capabilities</a>
                    <a onClick={() => scrollToSection(footerRef)}>About</a>
                </div>

                <div className="footer-copy">
                    © 2026 LangChain AI Workspace. All rights reserved.
                </div>
            </footer>

            {/* User Authentication Modal */}
            {showAuthModal && (
                <div className="modal-overlay" onClick={() => setShowAuthModal(false)}>
                    <div className="auth-modal-card" onClick={(e) => e.stopPropagation()}>
                        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                            <h3 style={{ fontFamily: "var(--font-heading)" }}>User Authentication</h3>
                            <button onClick={() => setShowAuthModal(false)} style={{ background: "none", border: "none", color: "#fff", cursor: "pointer" }}>
                                <i className="fa-solid fa-xmark"></i>
                            </button>
                        </div>
                        <p style={{ fontSize: "12px", color: "var(--text-secondary)", marginTop: "4px" }}>
                            Sign in to isolate your vector database & documents.
                        </p>

                        <div className="auth-tabs">
                            <button className={`auth-tab-btn ${authTab === "login" ? "active" : ""}`} onClick={() => setAuthTab("login")}>
                                Sign In
                            </button>
                            <button className={`auth-tab-btn ${authTab === "register" ? "active" : ""}`} onClick={() => setAuthTab("register")}>
                                Register
                            </button>
                        </div>

                        {authError && <div style={{ color: "#ef4444", fontSize: "12px", marginBottom: "10px" }}>{authError}</div>}

                        <form onSubmit={handleAuthSubmit}>
                            <div style={{ marginBottom: "12px" }}>
                                <label style={{ fontSize: "12px", color: "var(--text-secondary)" }}>Username</label>
                                <input 
                                    type="text" 
                                    className="form-input" 
                                    required 
                                    value={usernameInput}
                                    onChange={(e) => setUsernameInput(e.target.value)}
                                />
                            </div>
                            <div style={{ marginBottom: "16px" }}>
                                <label style={{ fontSize: "12px", color: "var(--text-secondary)" }}>Password</label>
                                <input 
                                    type="password" 
                                    className="form-input" 
                                    required 
                                    value={passwordInput}
                                    onChange={(e) => setPasswordInput(e.target.value)}
                                />
                            </div>
                            <button type="submit" className="btn-emerald" style={{ width: "100%", justifyContent: "center" }}>
                                {authTab === "login" ? "Sign In" : "Create Account"}
                            </button>
                        </form>

                        {user && (
                            <button className="btn-dark" onClick={handleLogout} style={{ width: "100%", marginTop: "12px" }}>
                                Sign Out ({user.username})
                            </button>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);
