/* LegalEase AI — Complete React.js Frontend Application */
const { useState, useEffect, useRef, useMemo } = React;

const DISCLAIMER_TEXT =
  "LegalEase AI provides simplified explanations for informational purposes only. It does not replace professional legal advice. Consult a qualified lawyer before making important legal decisions.";

const SUGGESTED_QUESTIONS = [
  "What does this agreement mean?",
  "What are my responsibilities?",
  "Can I terminate this agreement?",
  "Are there any hidden charges?",
  "What happens if I break this condition?",
];

/* ------------------ Crisp Inline Icons ------------------ */
const Icon = ({ name, className = "w-5 h-5" }) => {
  const props = {
    className,
    fill: "none",
    stroke: "currentColor",
    strokeWidth: "1.8",
    strokeLinecap: "round",
    strokeLinejoin: "round",
    viewBox: "0 0 24 24",
  };
  switch (name) {
    case "scale":
      return (
        <svg {...props}>
          <path d="M12 3v18" />
          <path d="M5 7h14" />
          <path d="M5 7l-3 7a3 3 0 0 0 6 0L5 7z" />
          <path d="M19 7l-3 7a3 3 0 0 0 6 0l-3-7z" />
          <path d="M8 21h8" />
        </svg>
      );
    case "upload":
      return (
        <svg {...props}>
          <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
          <polyline points="17 8 12 3 7 8" />
          <line x1="12" y1="3" x2="12" y2="15" />
        </svg>
      );
    case "file":
      return (
        <svg {...props}>
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
          <polyline points="14 2 14 8 20 8" />
          <line x1="8" y1="13" x2="16" y2="13" />
          <line x1="8" y1="17" x2="13" y2="17" />
        </svg>
      );
    case "sparkles":
      return (
        <svg {...props}>
          <path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z" />
          <path d="M19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15z" />
        </svg>
      );
    case "shield":
      return (
        <svg {...props}>
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
          <path d="M9 12l2 2 4-4" />
        </svg>
      );
    case "alert":
      return (
        <svg {...props}>
          <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
          <line x1="12" y1="9" x2="12" y2="13" />
          <line x1="12" y1="17" x2="12.01" y2="17" />
        </svg>
      );
    case "calendar":
      return (
        <svg {...props}>
          <rect x="3" y="4" width="18" height="18" rx="2" />
          <line x1="16" y1="2" x2="16" y2="6" />
          <line x1="8" y1="2" x2="8" y2="6" />
          <line x1="3" y1="10" x2="21" y2="10" />
        </svg>
      );
    case "dollar":
      return (
        <svg {...props}>
          <line x1="12" y1="1" x2="12" y2="23" />
          <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
        </svg>
      );
    case "check":
      return (
        <svg {...props}>
          <polyline points="20 6 9 17 4 12" />
        </svg>
      );
    case "copy":
      return (
        <svg {...props}>
          <rect x="9" y="9" width="13" height="13" rx="2" />
          <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
        </svg>
      );
    case "download":
      return (
        <svg {...props}>
          <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
          <polyline points="7 10 12 15 17 10" />
          <line x1="12" y1="15" x2="12" y2="3" />
        </svg>
      );
    case "trash":
      return (
        <svg {...props}>
          <polyline points="3 6 5 6 21 6" />
          <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
          <path d="M10 11v6" />
          <path d="M14 11v6" />
          <path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2" />
        </svg>
      );
    case "chat":
      return (
        <svg {...props}>
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
        </svg>
      );
    case "send":
      return (
        <svg {...props}>
          <line x1="22" y1="2" x2="11" y2="13" />
          <polygon points="22 2 15 22 11 13 2 9 22 2" />
        </svg>
      );
    case "clock":
      return (
        <svg {...props}>
          <circle cx="12" cy="12" r="10" />
          <polyline points="12 6 12 12 16 14" />
        </svg>
      );
    case "globe":
      return (
        <svg {...props}>
          <circle cx="12" cy="12" r="10" />
          <line x1="2" y1="12" x2="22" y2="12" />
          <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
        </svg>
      );
    case "scan":
      return (
        <svg {...props}>
          <path d="M3 7V5a2 2 0 0 1 2-2h2" />
          <path d="M17 3h2a2 2 0 0 1 2 2v2" />
          <path d="M21 17v2a2 2 0 0 1-2 2h-2" />
          <path d="M7 21H5a2 2 0 0 1-2-2v-2" />
          <line x1="7" y1="12" x2="17" y2="12" />
        </svg>
      );
    case "book":
      return (
        <svg {...props}>
          <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
          <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
        </svg>
      );
    case "x":
      return (
        <svg {...props}>
          <line x1="18" y1="6" x2="6" y2="18" />
          <line x1="6" y1="6" x2="18" y2="18" />
        </svg>
      );
    case "menu":
      return (
        <svg {...props}>
          <line x1="3" y1="6" x2="21" y2="6" />
          <line x1="3" y1="12" x2="21" y2="12" />
          <line x1="3" y1="18" x2="21" y2="18" />
        </svg>
      );
    case "arrow-right":
      return (
        <svg {...props}>
          <line x1="5" y1="12" x2="19" y2="12" />
          <polyline points="12 5 19 12 12 19" />
        </svg>
      );
    case "info":
      return (
        <svg {...props}>
          <circle cx="12" cy="12" r="10" />
          <line x1="12" y1="16" x2="12" y2="12" />
          <line x1="12" y1="8" x2="12.01" y2="8" />
        </svg>
      );
    case "user":
      return (
        <svg {...props}>
          <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
          <circle cx="12" cy="7" r="4" />
        </svg>
      );
    case "replace":
      return (
        <svg {...props}>
          <polyline points="1 4 1 10 7 10" />
          <path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10" />
        </svg>
      );
    default:
      return null;
  }
};

/* ------------------ Helpers ------------------ */
function formatBytes(bytes) {
  if (!bytes) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB"];
  const i = Math.min(sizes.length - 1, Math.floor(Math.log(bytes) / Math.log(k)));
  return `${(bytes / Math.pow(k, i)).toFixed(i === 0 ? 0 : 1)} ${sizes[i]}`;
}

function formatDate(iso) {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

function riskBadgeStyle(level) {
  const l = String(level || "").toLowerCase();
  if (l.includes("high")) return "bg-red-50 text-red-800 border-red-200";
  if (l.includes("mod") || l.includes("med")) return "bg-amber-50 text-amber-800 border-amber-200";
  return "bg-emerald-50 text-emerald-800 border-emerald-200";
}

function severityBadgeStyle(sev) {
  const s = String(sev || "info").toLowerCase();
  if (s === "high") return "bg-red-100 text-red-800";
  if (s === "medium") return "bg-gold-100 text-gold-700";
  if (s === "low") return "bg-emerald-100 text-emerald-800";
  return "bg-navy-100 text-navy-800";
}

/* Highlight legal terms inside extracted text with interactive click/hover definitions */
function HighlightedLegalText({ text, terms, onSelectTerm }) {
  const segments = useMemo(() => {
    if (!text) return [];
    if (!terms || !terms.length) return [{ type: "text", value: text }];

    const termMap = new Map();
    const escaped = [];
    const sorted = [...terms]
      .filter((t) => t && t.term)
      .sort((a, b) => b.term.length - a.term.length);

    for (const t of sorted) {
      const key = t.term.toLowerCase();
      if (!termMap.has(key)) {
        termMap.set(key, t);
        escaped.push(t.term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
      }
    }
    if (!escaped.length) return [{ type: "text", value: text }];

    const regex = new RegExp(`\\b(${escaped.join("|")})\\b`, "gi");
    const result = [];
    let lastIndex = 0;
    let match;
    while ((match = regex.exec(text)) !== null) {
      if (match.index > lastIndex) {
        result.push({ type: "text", value: text.slice(lastIndex, match.index) });
      }
      const meta = termMap.get(match[0].toLowerCase()) || { term: match[0], plain_definition: "Legal term", severity: "medium" };
      result.push({ type: "term", value: match[0], meta });
      lastIndex = regex.lastIndex;
    }
    if (lastIndex < text.length) {
      result.push({ type: "text", value: text.slice(lastIndex) });
    }
    return result;
  }, [text, terms]);

  return (
    <span className="whitespace-pre-wrap leading-relaxed text-[14.5px] text-navy-900/90">
      {segments.map((seg, i) =>
        seg.type === "term" ? (
          <button
            key={i}
            type="button"
            title={seg.meta.plain_definition}
            onClick={() => onSelectTerm && onSelectTerm(seg.meta)}
            className={`legal-term legal-term-${seg.meta.severity || "medium"}`}
          >
            {seg.value}
          </button>
        ) : (
          <React.Fragment key={i}>{seg.value}</React.Fragment>
        )
      )}
    </span>
  );
}

/* Simple inline bold/newline formatter for chat replies */
function ChatMessageText({ text }) {
  const lines = String(text || "").split("\n");
  return (
    <div className="space-y-2 text-[14.5px] leading-relaxed">
      {lines.map((line, i) => {
        if (!line.trim()) return <div key={i} className="h-1" />;
        const isBullet = line.trim().startsWith("- ");
        const content = isBullet ? line.trim().slice(2) : line;
        const parts = content.split(/(\*\*[^*]+\*\*|_[^_]+_)/g);
        const rendered = parts.map((p, idx) => {
          if (p.startsWith("**") && p.endsWith("**")) {
            return <strong key={idx} className="font-semibold text-navy-900">{p.slice(2, -2)}</strong>;
          }
          if (p.startsWith("_") && p.endsWith("_")) {
            return <em key={idx} className="text-navy-700/80 text-[13px]">{p.slice(1, -1)}</em>;
          }
          return <React.Fragment key={idx}>{p}</React.Fragment>;
        });
        return isBullet ? (
          <div key={i} className="flex gap-2 pl-1">
            <span className="text-gold-600 font-bold">•</span>
            <span>{rendered}</span>
          </div>
        ) : (
          <p key={i}>{rendered}</p>
        );
      })}
    </div>
  );
}

/* ------------------ Hero Transformation Illustration ------------------ */
function HeroIllustration() {
  return (
    <div className="relative w-full max-w-lg mx-auto select-none">
      {/* Subtle ambient glow */}
      <div className="absolute -inset-4 bg-gradient-to-tr from-gold-200/50 via-transparent to-navy-100/60 rounded-[2rem] blur-2xl" />

      <div className="relative grid grid-cols-1 sm:grid-cols-2 gap-4 items-center">
        {/* Left: Scanned Legal Document with Live Scan Beam */}
        <div className="legal-card p-5 relative overflow-hidden bg-white border-cream-300 shadow-lg animate-float">
          <div className="flex items-center justify-between mb-3 pb-2 border-b border-cream-200">
            <div className="flex items-center gap-2">
              <span className="w-7 h-7 rounded-lg bg-navy-900 text-gold-400 flex items-center justify-center">
                <Icon name="scan" className="w-4 h-4" />
              </span>
              <span className="text-[11px] font-bold tracking-wider uppercase text-navy-700">Original Legal Doc</span>
            </div>
            <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-cream-200 text-navy-800">OCR</span>
          </div>

          <div className="space-y-2.5 text-[11px] leading-relaxed text-navy-900/75 font-serif">
            <div className="h-2.5 w-3/4 bg-navy-900/15 rounded" />
            <p className="bg-cream-100 rounded-lg p-2.5 border border-cream-200">
              “The <span className="bg-navy-100 text-navy-900 font-semibold px-1 rounded">lessee</span> shall{" "}
              <span className="bg-red-100 text-red-800 font-semibold px-1 rounded">indemnify</span> and{" "}
              <span className="bg-gold-100 text-gold-700 font-semibold px-1 rounded">hold harmless</span> the{" "}
              <span className="bg-navy-100 text-navy-900 font-semibold px-1 rounded">lessor</span> against claims…”
            </p>
            <div className="space-y-1.5">
              <div className="h-2 w-full bg-navy-900/10 rounded" />
              <div className="h-2 w-5/6 bg-navy-900/10 rounded" />
              <div className="h-2 w-4/6 bg-gold-200/80 rounded" />
            </div>
          </div>

          {/* Animated gold OCR scanning bar */}
          <div className="animate-scan pointer-events-none absolute left-0 right-0 top-12 h-[3px] bg-gradient-to-r from-transparent via-gold-500 to-transparent shadow-[0_0_12px_rgba(197,155,56,0.9)]" />
        </div>

        {/* Connector Badge */}
        <div className="hidden sm:flex absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-20 w-11 h-11 rounded-full bg-navy-900 text-gold-400 border-4 border-cream-100 shadow-lg items-center justify-center">
          <Icon name="arrow-right" className="w-5 h-5" />
        </div>

        {/* Right: Simple Everyday Explanation Card */}
        <div className="legal-card p-5 bg-navy-900 text-white border-navy-800 shadow-xl sm:mt-8">
          <div className="flex items-center gap-2 mb-3 pb-2 border-b border-white/10">
            <span className="w-7 h-7 rounded-lg bg-gold-500/20 text-gold-400 flex items-center justify-center">
              <Icon name="sparkles" className="w-4 h-4" />
            </span>
            <span className="text-[11px] font-bold tracking-wider uppercase text-gold-400">Plain English</span>
          </div>

          <p className="text-[12.5px] leading-relaxed text-cream-100 mb-4">
            “If you rent this property, you may be responsible for damages or legal claims related to how you use it. This protects the landlord.”
          </p>

          <div className="space-y-2">
            <div className="flex items-center gap-2 text-[11px] bg-white/10 rounded-lg px-2.5 py-1.5">
              <span className="w-2 h-2 rounded-full bg-emerald-400" />
              <span className="text-cream-100/90">Meaning preserved</span>
            </div>
            <div className="flex items-center gap-2 text-[11px] bg-white/10 rounded-lg px-2.5 py-1.5">
              <span className="w-2 h-2 rounded-full bg-gold-400" />
              <span className="text-cream-100/90">Risk &amp; penalty flagged</span>
            </div>
            <div className="flex items-center gap-2 text-[11px] bg-white/10 rounded-lg px-2.5 py-1.5">
              <span className="w-2 h-2 rounded-full bg-sky-300" />
              <span className="text-cream-100/90">Page 1, Section 3 cited</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ------------------ Auth Modal ------------------ */
function AuthModal({ open, initialMode, onClose, onSuccess }) {
  const [mode, setMode] = useState(initialMode || "login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setMode(initialMode || "login");
    setError("");
  }, [open, initialMode]);

  if (!open) return null;

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const endpoint = mode === "signup" ? "/api/auth/signup" : "/api/auth/login";
      const payload = mode === "signup" ? { name, email, password } : { email, password };
      const res = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Authentication failed.");
      onSuccess(data.user, data.token);
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-navy-950/60 backdrop-blur-sm p-4">
      <div className="legal-card w-full max-w-md p-6 sm:p-8 relative animate-fade-up">
        <button
          onClick={onClose}
          className="absolute right-4 top-4 p-2 rounded-full text-navy-700 hover:bg-cream-200 transition"
          aria-label="Close"
        >
          <Icon name="x" className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-2.5 mb-2">
          <div className="w-9 h-9 rounded-xl bg-navy-900 text-gold-400 flex items-center justify-center">
            <Icon name="scale" className="w-5 h-5" />
          </div>
          <span className="font-serif text-xl font-bold text-navy-900">LegalEase AI</span>
        </div>

        <h3 className="font-serif text-2xl font-bold text-navy-900 mt-3">
          {mode === "signup" ? "Create your account" : "Welcome back"}
        </h3>
        <p className="text-sm text-navy-700/80 mt-1">
          {mode === "signup"
            ? "Save and securely manage your translated legal documents."
            : "Sign in to access your saved legal document analyses."}
        </p>

        {error && (
          <div className="mt-4 p-3 rounded-xl bg-red-50 border border-red-200 text-sm text-red-800">
            {error}
          </div>
        )}

        <form onSubmit={submit} className="mt-5 space-y-4">
          {mode === "signup" && (
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wide text-navy-800 mb-1.5">
                Full Name
              </label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Priya Sharma"
                className="w-full px-3.5 py-2.5 rounded-xl border border-cream-300 bg-cream-50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-gold-400"
              />
            </div>
          )}
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-navy-800 mb-1.5">
              Email Address
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="w-full px-3.5 py-2.5 rounded-xl border border-cream-300 bg-cream-50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-gold-400"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-navy-800 mb-1.5">
              Password
            </label>
            <input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 6 characters"
              className="w-full px-3.5 py-2.5 rounded-xl border border-cream-300 bg-cream-50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-gold-400"
            />
          </div>
          <button
            type="submit"
            disabled={busy}
            className="btn-navy w-full py-3 rounded-xl font-semibold text-sm"
          >
            {busy ? "Please wait..." : mode === "signup" ? "Create Account" : "Sign In"}
          </button>
        </form>

        <div className="mt-5 text-center text-sm text-navy-700/80">
          {mode === "signup" ? (
            <>
              Already have an account?{" "}
              <button onClick={() => setMode("login")} className="font-semibold text-gold-700 hover:underline">
                Log in
              </button>
            </>
          ) : (
            <>
              New to LegalEase AI?{" "}
              <button onClick={() => setMode("signup")} className="font-semibold text-gold-700 hover:underline">
                Sign up
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

/* ------------------ Delete Confirmation Modal ------------------ */
function ConfirmModal({ open, title, message, onCancel, onConfirm, busy }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-navy-950/60 backdrop-blur-sm p-4">
      <div className="legal-card w-full max-w-md p-6 animate-fade-up">
        <div className="w-11 h-11 rounded-2xl bg-red-50 text-red-700 flex items-center justify-center mb-3">
          <Icon name="trash" className="w-5 h-5" />
        </div>
        <h3 className="font-serif text-xl font-bold text-navy-900">{title}</h3>
        <p className="text-sm text-navy-700/80 mt-2 leading-relaxed">{message}</p>
        <div className="flex items-center justify-end gap-3 mt-6">
          <button
            onClick={onCancel}
            disabled={busy}
            className="px-4 py-2 rounded-xl text-sm font-semibold text-navy-800 bg-cream-200 hover:bg-cream-300 transition"
          >
            Cancel
          </button>
          <button
            onClick={onConfirm}
            disabled={busy}
            className="px-4 py-2 rounded-xl text-sm font-semibold text-white bg-red-700 hover:bg-red-800 transition"
          >
            {busy ? "Deleting..." : "Delete Securely"}
          </button>
        </div>
      </div>
    </div>
  );
}

/* ------------------ Main App ------------------ */
function App() {
  const [view, setView] = useState("home"); // home | analyze | results | history
  const [mobileMenu, setMobileMenu] = useState(false);
  const [health, setHealth] = useState(null);
  const [samples, setSamples] = useState([]);
  const [language, setLanguage] = useState("en");

  // Auth state
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(() => localStorage.getItem("legalease_token") || "");
  const [authModal, setAuthModal] = useState({ open: false, mode: "login" });

  // Upload & analysis state
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [isDragging, setIsDragging] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisStep, setAnalysisStep] = useState(0);
  const [uploadError, setUploadError] = useState("");
  const fileInputRef = useRef(null);

  // Active document & history
  const [activeDoc, setActiveDoc] = useState(null);
  const [history, setHistory] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [activeInsightTab, setActiveInsightTab] = useState("important_points");
  const [selectedTerm, setSelectedTerm] = useState(null);
  const [copiedToast, setCopiedToast] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  // Chatbot state
  const [chatInput, setChatInput] = useState("");
  const [chatBusy, setChatBusy] = useState(false);
  const chatEndRef = useRef(null);

  const authHeaders = () => (token ? { Authorization: `Bearer ${token}` } : {});

  // Initial load
  useEffect(() => {
    fetch("/api/health")
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => {});
    fetch("/api/samples")
      .then((r) => r.json())
      .then((d) => setSamples(d.samples || []))
      .catch(() => {});
  }, []);

  // Validate stored token
  useEffect(() => {
    if (!token) {
      setUser(null);
      return;
    }
    fetch("/api/auth/me", { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((d) => setUser(d.user))
      .catch(() => {
        localStorage.removeItem("legalease_token");
        setToken("");
        setUser(null);
      });
  }, [token]);

  // Clean up object URLs
  useEffect(() => {
    if (!selectedFile) {
      setPreviewUrl("");
      return;
    }
    const url = URL.createObjectURL(selectedFile);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [selectedFile]);

  const loadHistory = async () => {
    setLoadingHistory(true);
    try {
      const r = await fetch("/api/documents", { headers: authHeaders() });
      const d = await r.json();
      setHistory(d.documents || []);
    } catch {
      setHistory([]);
    } finally {
      setLoadingHistory(false);
    }
  };

  useEffect(() => {
    if (view === "history") loadHistory();
  }, [view]);

  const handleAuthSuccess = (newUser, newToken) => {
    setUser(newUser);
    setToken(newToken);
    localStorage.setItem("legalease_token", newToken);
  };

  const handleLogout = () => {
    localStorage.removeItem("legalease_token");
    setToken("");
    setUser(null);
  };

  const scrollToSection = (id) => {
    setMobileMenu(false);
    if (view !== "home") {
      setView("home");
      setTimeout(() => {
        const el = document.getElementById(id);
        if (el) el.scrollIntoView({ behavior: "smooth" });
      }, 120);
    } else {
      const el = document.getElementById(id);
      if (el) el.scrollIntoView({ behavior: "smooth" });
    }
  };

  const validateAndSetFile = (file) => {
    setUploadError("");
    if (!file) return;
    const allowed = [".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".tif", ".pdf"];
    const name = file.name.toLowerCase();
    const okExt = allowed.some((ext) => name.endsWith(ext));
    if (!okExt) {
      setUploadError("Unsupported file format. Please upload a JPG, PNG, WEBP, TIFF image or PDF document.");
      return;
    }
    if (file.size > 15 * 1024 * 1024) {
      setUploadError("File size exceeds 15 MB. Please upload a smaller image or PDF.");
      return;
    }
    setSelectedFile(file);
  };

  const runAnalysisProgress = () => {
    setAnalysisStep(1);
    const t1 = setTimeout(() => setAnalysisStep(2), 1400);
    const t2 = setTimeout(() => setAnalysisStep(3), 3100);
    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
    };
  };

  const handleAnalyzeUpload = async () => {
    if (!selectedFile) {
      setUploadError("Please upload a document image or PDF first.");
      return;
    }
    setUploadError("");
    setAnalyzing(true);
    const stopTimer = runAnalysisProgress();
    try {
      const form = new FormData();
      form.append("file", selectedFile);
      form.append("language", language);
      const res = await fetch("/api/documents/analyze", {
        method: "POST",
        headers: authHeaders(),
        body: form,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Could not analyze document.");
      setActiveDoc(data.document);
      setActiveInsightTab("important_points");
      setSelectedTerm(null);
      setView("results");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      setUploadError(err.message);
    } finally {
      stopTimer();
      setAnalyzing(false);
      setAnalysisStep(0);
    }
  };

  const handleAnalyzeSample = async (sampleId) => {
    setUploadError("");
    setAnalyzing(true);
    const stopTimer = runAnalysisProgress();
    try {
      const res = await fetch(`/api/samples/${sampleId}/analyze?language=${encodeURIComponent(language)}`, {
        method: "POST",
        headers: authHeaders(),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Could not analyze sample document.");
      setActiveDoc(data.document);
      setActiveInsightTab("important_points");
      setSelectedTerm(null);
      setView("results");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      setUploadError(err.message);
    } finally {
      stopTimer();
      setAnalyzing(false);
      setAnalysisStep(0);
    }
  };

  const openDocument = async (docId) => {
    try {
      const res = await fetch(`/api/documents/${docId}`, { headers: authHeaders() });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to load document.");
      setActiveDoc(data.document);
      setActiveInsightTab("important_points");
      setSelectedTerm(null);
      setView("results");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      alert(err.message);
    }
  };

  const confirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      const res = await fetch(`/api/documents/${deleteTarget.id}`, {
        method: "DELETE",
        headers: authHeaders(),
      });
      if (!res.ok) {
        const d = await res.json();
        throw new Error(d.error || "Failed to delete document.");
      }
      if (activeDoc && activeDoc.id === deleteTarget.id) {
        setActiveDoc(null);
        setView("analyze");
      }
      setHistory((prev) => prev.filter((item) => item.id !== deleteTarget.id));
      setDeleteTarget(null);
    } catch (err) {
      alert(err.message);
    } finally {
      setDeleting(false);
    }
  };

  const copySimplifiedText = async () => {
    if (!activeDoc) return;
    const a = activeDoc.analysis || {};
    const lines = [
      `LegalEase AI — Simplified Explanation`,
      `Document: ${activeDoc.original_filename}`,
      `Type: ${a.document_type || "Legal Document"}`,
      "",
      "OVERVIEW:",
      a.document_overview || "",
      "",
      "CLAUSE-BY-CLAUSE EXPLANATIONS:",
      ...(a.clauses || []).map(
        (c) => `\n[${c.section_ref} - ${c.title} | Page ${c.page_number}]\n${c.simple_explanation}`
      ),
      "",
      `DISCLAIMER: ${DISCLAIMER_TEXT}`,
    ];
    try {
      await navigator.clipboard.writeText(lines.join("\n"));
      setCopiedToast(true);
      setTimeout(() => setCopiedToast(false), 2200);
    } catch {
      alert("Could not copy automatically. Please select and copy the text.");
    }
  };

  const sendQuestion = async (questionText) => {
    const q = (questionText || chatInput).trim();
    if (!q || !activeDoc || chatBusy) return;
    setChatInput("");
    setChatBusy(true);
    const tempId = `tmp-${Date.now()}`;
    setActiveDoc((prev) => ({
      ...prev,
      chat_messages: [
        ...(prev.chat_messages || []),
        { id: tempId, role: "user", content: q, citations: [], grounded: true },
      ],
    }));

    try {
      const res = await fetch(`/api/documents/${activeDoc.id}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeaders() },
        body: JSON.stringify({ question: q, language }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to get answer.");
      setActiveDoc((prev) => ({
        ...prev,
        chat_messages: [
          ...(prev.chat_messages || []).filter((m) => m.id !== tempId),
          data.user_message,
          data.assistant_message,
        ],
      }));
      setTimeout(() => chatEndRef.current && chatEndRef.current.scrollIntoView({ behavior: "smooth" }), 80);
    } catch (err) {
      setActiveDoc((prev) => ({
        ...prev,
        chat_messages: [
          ...(prev.chat_messages || []),
          { id: `err-${Date.now()}`, role: "assistant", content: `Error: ${err.message}`, citations: [], grounded: false },
        ],
      }));
    } finally {
      setChatBusy(false);
    }
  };

  /* ------------------ Navbar ------------------ */
  const renderNavbar = () => (
    <header className="sticky top-0 z-40 glass-nav">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-18 py-3 flex items-center justify-between gap-4">
        {/* Logo */}
        <button
          onClick={() => { setView("home"); window.scrollTo({ top: 0, behavior: "smooth" }); }}
          className="flex items-center gap-2.5 group text-left"
        >
          <div className="w-10 h-10 rounded-xl bg-navy-900 text-gold-400 flex items-center justify-center shadow-sm group-hover:scale-105 transition">
            <Icon name="scale" className="w-5 h-5" />
          </div>
          <div>
            <div className="font-serif font-bold text-xl tracking-tight text-navy-900 leading-none">
              LegalEase <span className="text-gold-600">AI</span>
            </div>
            <div className="text-[10px] uppercase tracking-[0.16em] text-navy-700/70 font-semibold mt-0.5">
              Document Translator
            </div>
          </div>
        </button>

        {/* Desktop Links */}
        <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-navy-800">
          <button
            onClick={() => { setView("home"); window.scrollTo({ top: 0, behavior: "smooth" }); }}
            className={`hover:text-gold-700 transition ${view === "home" ? "text-navy-900 font-semibold" : ""}`}
          >
            Home
          </button>
          <button onClick={() => scrollToSection("how-it-works")} className="hover:text-gold-700 transition">
            How It Works
          </button>
          <button onClick={() => scrollToSection("features")} className="hover:text-gold-700 transition">
            Features
          </button>
          <button onClick={() => scrollToSection("about")} className="hover:text-gold-700 transition">
            About
          </button>
          <button
            onClick={() => setView("history")}
            className={`hover:text-gold-700 transition flex items-center gap-1.5 ${view === "history" ? "text-gold-700 font-semibold" : ""}`}
          >
            <Icon name="clock" className="w-4 h-4" />
            History
          </button>
        </nav>

        {/* Actions */}
        <div className="hidden md:flex items-center gap-3">
          <button
            onClick={() => setView("analyze")}
            className="btn-navy px-4 py-2 rounded-xl text-sm font-semibold flex items-center gap-1.5"
          >
            <Icon name="upload" className="w-4 h-4" />
            Analyze
          </button>

          {user ? (
            <div className="flex items-center gap-2 pl-2 border-l border-cream-300">
              <div className="w-8 h-8 rounded-full bg-gold-100 text-navy-900 font-bold text-xs flex items-center justify-center border border-gold-300">
                {user.name.charAt(0).toUpperCase()}
              </div>
              <span className="text-sm font-semibold text-navy-900 max-w-[110px] truncate">{user.name}</span>
              <button
                onClick={handleLogout}
                className="text-xs font-semibold text-navy-700/70 hover:text-red-700 px-2 py-1"
              >
                Logout
              </button>
            </div>
          ) : (
            <button
              onClick={() => setAuthModal({ open: true, mode: "login" })}
              className="btn-gold-outline px-4 py-2 rounded-xl text-sm font-semibold"
            >
              Login / Sign Up
            </button>
          )}
        </div>

        {/* Mobile menu button */}
        <button
          onClick={() => setMobileMenu(!mobileMenu)}
          className="md:hidden p-2 rounded-xl text-navy-900 hover:bg-cream-200"
          aria-label="Toggle Menu"
        >
          <Icon name={mobileMenu ? "x" : "menu"} className="w-6 h-6" />
        </button>
      </div>

      {/* Mobile drawer */}
      {mobileMenu && (
        <div className="md:hidden border-t border-cream-300 bg-cream-50 px-4 py-4 space-y-2 shadow-lg">
          <button onClick={() => { setView("home"); setMobileMenu(false); }} className="block w-full text-left px-3 py-2 rounded-lg font-medium hover:bg-cream-200">Home</button>
          <button onClick={() => scrollToSection("how-it-works")} className="block w-full text-left px-3 py-2 rounded-lg font-medium hover:bg-cream-200">How It Works</button>
          <button onClick={() => scrollToSection("features")} className="block w-full text-left px-3 py-2 rounded-lg font-medium hover:bg-cream-200">Features</button>
          <button onClick={() => scrollToSection("about")} className="block w-full text-left px-3 py-2 rounded-lg font-medium hover:bg-cream-200">About</button>
          <button onClick={() => { setView("history"); setMobileMenu(false); }} className="block w-full text-left px-3 py-2 rounded-lg font-medium hover:bg-cream-200">History</button>
          <div className="pt-2 flex flex-col gap-2 border-t border-cream-200">
            <button onClick={() => { setView("analyze"); setMobileMenu(false); }} className="btn-navy w-full py-2.5 rounded-xl font-semibold text-sm">Analyze My Document</button>
            {user ? (
              <button onClick={() => { handleLogout(); setMobileMenu(false); }} className="btn-gold-outline w-full py-2.5 rounded-xl font-semibold text-sm">Logout ({user.name})</button>
            ) : (
              <button onClick={() => { setAuthModal({ open: true, mode: "login" }); setMobileMenu(false); }} className="btn-gold-outline w-full py-2.5 rounded-xl font-semibold text-sm">Login / Sign Up</button>
            )}
          </div>
        </div>
      )}
    </header>
  );

  /* ------------------ Homepage View ------------------ */
  const renderHome = () => (
    <main className="animate-fade-up">
      {/* Hero Section */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-12 pb-20 lg:pt-20 lg:pb-24">
        <div className="grid lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-6 space-y-6">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-gold-100 border border-gold-200 text-gold-700 text-xs font-semibold tracking-wide">
              <Icon name="sparkles" className="w-3.5 h-3.5" />
              <span>AI Legal Clarity • OCR + RAG Verified</span>
            </div>

            <h1 className="font-serif text-4xl sm:text-5xl lg:text-[58px] font-bold text-navy-900 leading-[1.08] tracking-tight">
              Legal Documents{" "}
              <span className="relative inline-block">
                Made Simple.
                <span className="block h-1.5 mt-1 rounded-full bg-gradient-to-r from-gold-500 to-gold-400/50" />
              </span>
            </h1>

            <p className="text-lg sm:text-xl text-navy-700/85 leading-relaxed max-w-xl">
              Upload your legal document. Let AI translate complicated legal language into words you can actually understand.
            </p>

            <div className="flex flex-wrap gap-4 pt-2">
              <button
                onClick={() => setView("analyze")}
                className="btn-navy px-7 py-4 rounded-2xl text-base font-semibold flex items-center gap-2.5 shadow-lg"
              >
                <Icon name="upload" className="w-5 h-5 text-gold-400" />
                Analyze My Document
              </button>
              <button
                onClick={() => scrollToSection("how-it-works")}
                className="btn-gold-outline px-7 py-4 rounded-2xl text-base font-semibold flex items-center gap-2"
              >
                How It Works
                <Icon name="arrow-right" className="w-4 h-4" />
              </button>
            </div>

            <div className="flex flex-wrap items-center gap-x-6 gap-y-2 pt-3 text-sm text-navy-700/80 font-medium">
              <span className="flex items-center gap-1.5"><Icon name="scan" className="w-4 h-4 text-gold-600" /> JPG, PNG &amp; PDF</span>
              <span className="flex items-center gap-1.5"><Icon name="shield" className="w-4 h-4 text-gold-600" /> Meaning Preserved</span>
              <span className="flex items-center gap-1.5"><Icon name="book" className="w-4 h-4 text-gold-600" /> Page-Cited Answers</span>
            </div>
          </div>

          <div className="lg:col-span-6">
            <HeroIllustration />
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="bg-cream-200/60 border-y border-cream-300 py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <span className="text-xs font-bold uppercase tracking-[0.2em] text-gold-700">Three Intelligent Steps</span>
            <h2 className="font-serif text-3xl sm:text-4xl font-bold text-navy-900 mt-2">
              From Dense Legalese to Everyday Clarity
            </h2>
            <p className="text-navy-700/80 mt-3">
              Every uploaded photograph or PDF passes through a transparent, grounded three-stage pipeline designed to preserve your exact legal terms.
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-7">
            {[
              {
                step: "01",
                icon: "scan",
                title: "OCR Text Extraction",
                desc: "Upload a JPG, PNG, scanned photograph, or PDF. Our multi-tier OCR pipeline extracts text page by page while checking image clarity.",
              },
              {
                step: "02",
                icon: "book",
                title: "Legal Language Understanding",
                desc: "Identifies legal terminology, obligations, payment conditions, penalties, dates, deadlines, exceptions, and potential risks inside every clause.",
              },
              {
                step: "03",
                icon: "sparkles",
                title: "Plain Translation & RAG Chat",
                desc: "Translates each clause into simple everyday English without dropping important conditions — then answers follow-up questions with exact page citations.",
              },
            ].map((item) => (
              <div key={item.step} className="legal-card legal-card-hover p-7 relative">
                <div className="flex items-center justify-between mb-5">
                  <div className="w-12 h-12 rounded-2xl bg-navy-900 text-gold-400 flex items-center justify-center">
                    <Icon name={item.icon} className="w-6 h-6" />
                  </div>
                  <span className="font-serif text-3xl font-bold text-gold-500/40">{item.step}</span>
                </div>
                <h3 className="font-serif text-xl font-bold text-navy-900 mb-2.5">{item.title}</h3>
                <p className="text-sm text-navy-700/80 leading-relaxed">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Side-by-Side Example */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20">
        <div className="legal-card overflow-hidden">
          <div className="bg-navy-900 px-6 sm:px-10 py-5 flex flex-wrap items-center justify-between gap-3">
            <div>
              <span className="text-[11px] uppercase tracking-[0.18em] text-gold-400 font-bold">Real Translation Example</span>
              <h3 className="font-serif text-xl sm:text-2xl font-bold text-white mt-0.5">See the Difference Side by Side</h3>
            </div>
            <button onClick={() => setView("analyze")} className="px-4 py-2 rounded-xl bg-gold-500 hover:bg-gold-400 text-navy-950 font-semibold text-sm transition">
              Try With Your Document
            </button>
          </div>

          <div className="grid md:grid-cols-2 divide-y md:divide-y-0 md:divide-x divide-cream-300">
            <div className="p-6 sm:p-10 bg-cream-50">
              <div className="inline-flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-navy-700 mb-3">
                <span className="w-2.5 h-2.5 rounded-full bg-navy-900" />
                Original Legal Text
              </div>
              <p className="font-serif text-[17px] leading-relaxed text-navy-900">
                “The <span className="legal-term legal-term-low">lessee</span> shall{" "}
                <span className="legal-term legal-term-high">indemnify</span> and{" "}
                <span className="legal-term legal-term-high">hold harmless</span> the{" "}
                <span className="legal-term legal-term-low">lessor</span> against any claims, damages,{" "}
                <span className="legal-term legal-term-medium">liabilities</span>, or expenses arising from the use of the premises.”
              </p>
            </div>
            <div className="p-6 sm:p-10 bg-white">
              <div className="inline-flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-emerald-700 mb-3">
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-600" />
                Simple Explanation
              </div>
              <p className="text-[16.5px] leading-relaxed text-navy-900">
                “If you rent this property, you may be responsible for certain losses, damages, or legal claims related to how you use it. This clause protects the property owner from those claims.”
              </p>
              <div className="mt-4 flex flex-wrap gap-2">
                <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-red-50 text-red-800 border border-red-200">Potential Risk: Financial Liability</span>
                <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-navy-100 text-navy-800">Preserves Full Meaning</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-20">
        <div className="text-center max-w-2xl mx-auto mb-14">
          <span className="text-xs font-bold uppercase tracking-[0.2em] text-gold-700">Built for Real People</span>
          <h2 className="font-serif text-3xl sm:text-4xl font-bold text-navy-900 mt-2">
            Everything You Need to Read Before You Sign
          </h2>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {[
            { icon: "scan", title: "Smart Photo & PDF Upload", desc: "Drag and drop JPG, PNG, scanned photos, or multi-page PDFs with instant document preview and replace/remove controls." },
            { icon: "file", title: "Highlighted Legal Terms", desc: "Interactive color-coded highlights inside your extracted text explain jargon like indemnity, lock-in, and liquidated damages on click." },
            { icon: "alert", title: "Risk, Penalty & Date Alerts", desc: "Automatically surfaces responsibilities, payment terms, late penalties, lock-in risks, and critical notice deadlines." },
            { icon: "chat", title: "RAG Legal Assistant Chat", desc: "Ask questions about your exact document. Uses Sentence Transformers vector search and cites page numbers and sections." },
            { icon: "download", title: "Downloadable PDF Reports", desc: "Export clean, navy-and-gold formatted plain-language reports to share, print, or review with a qualified lawyer." },
            { icon: "globe", title: "Indian Language Ready", desc: "English active today with built-in architecture for Hindi, Tamil, Telugu, Kannada, Malayalam, Marathi, Bengali, and Gujarati." },
          ].map((f) => (
            <div key={f.title} className="legal-card legal-card-hover p-6">
              <div className="w-11 h-11 rounded-xl bg-gold-100 text-navy-900 flex items-center justify-center mb-4 border border-gold-200">
                <Icon name={f.icon} className="w-5 h-5" />
              </div>
              <h3 className="font-serif text-lg font-bold text-navy-900 mb-2">{f.title}</h3>
              <p className="text-sm text-navy-700/80 leading-relaxed">{f.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* About & Live Engine Status */}
      <section id="about" className="bg-navy-900 text-white py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-7 space-y-5">
            <span className="text-xs font-bold uppercase tracking-[0.2em] text-gold-400">About LegalEase AI</span>
            <h2 className="font-serif text-3xl sm:text-4xl font-bold leading-tight">
              Clarity Without Inventing Legal Terms.
            </h2>
            <p className="text-cream-200/90 leading-relaxed">
              Ordinary people sign rental leases, job contracts, NDAs, and loan agreements every day without truly understanding dense legal clauses. LegalEase AI bridges that gap by strictly grounding every explanation and chatbot answer in your extracted document — distinguishing clearly between what the document states and what it does not.
            </p>
            <p className="text-xs text-cream-200/75 border-l-2 border-gold-500 pl-4 leading-relaxed">
              {DISCLAIMER_TEXT}
            </p>
          </div>

          <div className="lg:col-span-5">
            <div className="bg-navy-800/80 border border-white/10 rounded-2xl p-6 space-y-4">
              <div className="flex items-center justify-between border-b border-white/10 pb-3">
                <span className="text-sm font-semibold text-gold-400">Live Backend Diagnostics</span>
                <span className="flex items-center gap-1.5 text-xs text-emerald-300 font-semibold">
                  <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" /> Online
                </span>
              </div>
              <div className="space-y-3 text-sm">
                <div className="flex justify-between gap-4">
                  <span className="text-cream-200/70">Analysis Mode</span>
                  <span className="font-semibold text-right">
                    {health?.mode === "llm" ? `${health.llm_provider.toUpperCase()} LLM API` : "Local Demo Mode (NLP)"}
                  </span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-cream-200/70">OCR Engines</span>
                  <span className="font-semibold text-right">
                    {[
                      health?.ocr?.vision_llm ? "Vision LLM" : null,
                      health?.ocr?.tesseract ? "Tesseract" : null,
                      health?.ocr?.windows_ocr ? "Windows OCR" : null,
                      "pypdf",
                    ]
                      .filter(Boolean)
                      .join(", ")}
                  </span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-cream-200/70">Embeddings</span>
                  <span className="font-semibold text-right text-xs">{health?.rag?.embedding_model || "all-MiniLM-L6-v2"}</span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-cream-200/70">Vector Store</span>
                  <span className="font-semibold text-right text-xs">{health?.rag?.vector_store || "Persisted Cosine Index"}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </main>
  );

  /* ------------------ Analyze / Upload View ------------------ */
  const renderAnalyze = () => {
    const isPdf = selectedFile && selectedFile.name.toLowerCase().endsWith(".pdf");
    return (
      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 animate-fade-up">
        <div className="text-center mb-8">
          <span className="text-xs font-bold uppercase tracking-[0.2em] text-gold-700">Document Analysis Workspace</span>
          <h1 className="font-serif text-3xl sm:text-4xl font-bold text-navy-900 mt-2">
            Upload Your Legal Document
          </h1>
          <p className="text-navy-700/80 mt-2 max-w-xl mx-auto">
            Drop a clear photograph, scanned image (JPG, PNG), or PDF document to extract text, simplify every clause, and ask grounded questions.
          </p>
        </div>

        {/* Demo Mode Transparency Banner */}
        {health && health.mode !== "llm" && (
          <div className="mb-6 p-4 rounded-2xl bg-gold-100 border border-gold-200 flex items-start gap-3 text-sm text-navy-900">
            <Icon name="info" className="w-5 h-5 text-gold-700 shrink-0 mt-0.5" />
            <div>
              <strong className="font-semibold">Demo Mode Active (No LLM API Key Configured):</strong>{" "}
              Your document will still undergo real text extraction (PDF/OCR), live local NLP clause simplification, and real Sentence Transformers RAG indexing. To enable full LLM reasoning and Indian-language translation, add <code className="bg-white/80 px-1.5 py-0.5 rounded text-xs">OPENAI_API_KEY</code>, <code className="bg-white/80 px-1.5 py-0.5 rounded text-xs">OPENROUTER_API_KEY</code>, or <code className="bg-white/80 px-1.5 py-0.5 rounded text-xs">GEMINI_API_KEY</code> to <code className="bg-white/80 px-1.5 py-0.5 rounded text-xs">.env</code>.
            </div>
          </div>
        )}

        <div className="legal-card p-6 sm:p-8 space-y-6">
          {/* Dropzone or Preview */}
          {!selectedFile ? (
            <div
              onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={(e) => {
                e.preventDefault();
                setIsDragging(false);
                if (e.dataTransfer.files && e.dataTransfer.files[0]) validateAndSetFile(e.dataTransfer.files[0]);
              }}
              onClick={() => fileInputRef.current && fileInputRef.current.click()}
              className={`dropzone cursor-pointer p-10 sm:p-14 text-center ${isDragging ? "drag-active" : ""}`}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".jpg,.jpeg,.png,.webp,.bmp,.tiff,.tif,.pdf"
                className="hidden"
                onChange={(e) => e.target.files && e.target.files[0] && validateAndSetFile(e.target.files[0])}
              />
              <div className="w-16 h-16 mx-auto rounded-2xl bg-navy-900 text-gold-400 flex items-center justify-center shadow-md mb-5">
                <Icon name="upload" className="w-8 h-8" />
              </div>
              <h3 className="font-serif text-xl sm:text-2xl font-bold text-navy-900">
                Drag &amp; drop your document here
              </h3>
              <p className="text-sm text-navy-700/75 mt-2">
                or <span className="text-gold-700 font-semibold underline">click to browse files</span> from your device
              </p>
              <div className="mt-5 flex flex-wrap justify-center gap-2 text-xs font-semibold text-navy-700/80">
                <span className="px-3 py-1 rounded-full bg-white border border-cream-300">JPG / JPEG</span>
                <span className="px-3 py-1 rounded-full bg-white border border-cream-300">PNG / WEBP</span>
                <span className="px-3 py-1 rounded-full bg-white border border-cream-300">Scanned Photos</span>
                <span className="px-3 py-1 rounded-full bg-white border border-cream-300">PDF (up to 15 MB)</span>
              </div>
            </div>
          ) : (
            <div className="rounded-2xl border border-cream-300 bg-cream-50 p-5">
              <div className="flex flex-wrap items-center justify-between gap-3 mb-4 pb-3 border-b border-cream-200">
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-11 h-11 rounded-xl bg-navy-900 text-gold-400 flex items-center justify-center shrink-0">
                    <Icon name="file" className="w-5 h-5" />
                  </div>
                  <div className="min-w-0">
                    <div className="font-semibold text-navy-900 truncate">{selectedFile.name}</div>
                    <div className="text-xs text-navy-700/75">
                      {isPdf ? "PDF Document" : "Image Document"} • {formatBytes(selectedFile.size)}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => fileInputRef.current && fileInputRef.current.click()}
                    disabled={analyzing}
                    className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-white border border-cream-300 hover:bg-cream-200 flex items-center gap-1.5"
                  >
                    <Icon name="replace" className="w-3.5 h-3.5" /> Replace
                  </button>
                  <button
                    type="button"
                    onClick={() => { setSelectedFile(null); setUploadError(""); }}
                    disabled={analyzing}
                    className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-red-50 text-red-700 border border-red-200 hover:bg-red-100 flex items-center gap-1.5"
                  >
                    <Icon name="trash" className="w-3.5 h-3.5" /> Remove
                  </button>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".jpg,.jpeg,.png,.webp,.bmp,.tiff,.tif,.pdf"
                    className="hidden"
                    onChange={(e) => e.target.files && e.target.files[0] && validateAndSetFile(e.target.files[0])}
                  />
                </div>
              </div>

              {/* Document Preview */}
              <div className="max-h-[380px] overflow-auto rounded-xl border border-cream-200 bg-white flex items-center justify-center p-2">
                {isPdf ? (
                  <iframe
                    src={previewUrl}
                    title="PDF Preview"
                    className="w-full h-[350px] rounded-lg"
                  />
                ) : (
                  <img
                    src={previewUrl}
                    alt="Uploaded document preview"
                    className="max-h-[350px] w-auto object-contain rounded-lg"
                  />
                )}
              </div>
            </div>
          )}

          {/* Language selector */}
          <div className="flex flex-wrap items-center justify-between gap-4 pt-1">
            <div className="flex items-center gap-2 text-sm">
              <Icon name="globe" className="w-4 h-4 text-gold-600" />
              <span className="font-semibold text-navy-800">Explanation Language:</span>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                disabled={analyzing}
                className="px-3 py-1.5 rounded-xl border border-cream-300 bg-cream-50 text-sm font-medium text-navy-900 focus:outline-none focus:ring-2 focus:ring-gold-400"
              >
                {(health?.languages || [{ code: "en", name: "English", native_name: "English", status: "active" }]).map((l) => (
                  <option key={l.code} value={l.code}>
                    {l.name} ({l.native_name}){l.status === "llm_ready" && health?.mode !== "llm" ? " — LLM Ready" : ""}
                  </option>
                ))}
              </select>
            </div>

            <button
              type="button"
              onClick={handleAnalyzeUpload}
              disabled={!selectedFile || analyzing}
              className="btn-navy px-8 py-3.5 rounded-2xl font-semibold text-base flex items-center gap-2 shadow-md w-full sm:w-auto justify-center"
            >
              <Icon name="sparkles" className="w-5 h-5 text-gold-400" />
              {analyzing ? "Analyzing Document..." : "Analyze Document"}
            </button>
          </div>

          {/* Animated 3-Step Loading Indicator */}
          {analyzing && (
            <div className="rounded-2xl bg-navy-900 text-white p-6 space-y-4 animate-fade-up">
              <div className="flex items-center justify-between">
                <h4 className="font-serif text-lg font-bold text-gold-400">Processing Your Legal Document</h4>
                <div className="w-5 h-5 border-2 border-gold-400 border-t-transparent rounded-full animate-spin" />
              </div>
              <div className="grid sm:grid-cols-3 gap-3 text-xs">
                {[
                  { id: 1, title: "Step 1: OCR Extraction", sub: "Reading pages & text" },
                  { id: 2, title: "Step 2: Legal Analysis", sub: "Clauses, terms & risks" },
                  { id: 3, title: "Step 3: Translation & RAG", sub: "Plain English + vectors" },
                ].map((s) => {
                  const done = analysisStep > s.id;
                  const active = analysisStep === s.id;
                  return (
                    <div
                      key={s.id}
                      className={`p-3 rounded-xl border transition ${
                        active
                          ? "bg-white/15 border-gold-400"
                          : done
                          ? "bg-emerald-500/15 border-emerald-400/50"
                          : "bg-white/5 border-white/10 opacity-60"
                      }`}
                    >
                      <div className="font-semibold flex items-center gap-1.5">
                        {done ? <Icon name="check" className="w-3.5 h-3.5 text-emerald-300" /> : null}
                        {s.title}
                      </div>
                      <div className="text-cream-200/80 mt-0.5">{s.sub}</div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Error Box */}
          {uploadError && (
            <div className="p-4 rounded-2xl bg-red-50 border border-red-200 flex items-start gap-3 text-sm text-red-900">
              <Icon name="alert" className="w-5 h-5 text-red-600 shrink-0 mt-0.5" />
              <div>
                <div className="font-semibold">Unable to process document</div>
                <p className="mt-0.5 leading-relaxed">{uploadError}</p>
              </div>
            </div>
          )}

          {/* Instant Sample Documents */}
          <div className="pt-5 border-t border-cream-200">
            <div className="text-xs font-bold uppercase tracking-wider text-navy-700/70 mb-3">
              No document handy? Test real extraction immediately with a sample:
            </div>
            <div className="grid sm:grid-cols-2 gap-3">
              {samples.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  disabled={analyzing}
                  onClick={() => handleAnalyzeSample(s.id)}
                  className="text-left p-4 rounded-xl border border-cream-300 bg-cream-50 hover:bg-gold-100/70 hover:border-gold-400 transition group"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-sm text-navy-900 group-hover:text-navy-950">{s.name}</span>
                    <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-navy-900 text-gold-400">
                      {s.type}
                    </span>
                  </div>
                  <p className="text-xs text-navy-700/75 mt-1.5 leading-relaxed">{s.description}</p>
                </button>
              ))}
            </div>
          </div>
        </div>
      </main>
    );
  };

  /* ------------------ Analysis Results View ------------------ */
  const renderResults = () => {
    if (!activeDoc) return renderAnalyze();
    const analysis = activeDoc.analysis || {};
    const clauses = analysis.clauses || [];
    const legalTerms = analysis.legal_terms || [];
    const chatMessages = activeDoc.chat_messages || [];

    const insightTabs = [
      { id: "important_points", label: "Important Points", icon: "info", items: analysis.important_points || [] },
      { id: "responsibilities", label: "Responsibilities", icon: "check", items: analysis.responsibilities || [] },
      { id: "payment_conditions", label: "Payments", icon: "dollar", items: analysis.payment_conditions || [] },
      { id: "penalties", label: "Penalties", icon: "alert", items: analysis.penalties || [] },
      { id: "potential_risks", label: "Potential Risks", icon: "shield", items: analysis.potential_risks || [] },
      { id: "important_dates", label: "Dates & Deadlines", icon: "calendar", items: analysis.important_dates || [] },
    ];
    const currentTab = insightTabs.find((t) => t.id === activeInsightTab) || insightTabs[0];

    return (
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 animate-fade-up">
        {/* Top Action Bar */}
        <div className="legal-card p-5 sm:p-6">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="space-y-2 min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-bold uppercase tracking-wider px-2.5 py-1 rounded-full bg-navy-900 text-gold-400">
                  {analysis.document_type || "Legal Document"}
                </span>
                <span className={`text-xs font-semibold px-2.5 py-1 rounded-full border ${riskBadgeStyle(analysis.overall_risk_level)}`}>
                  Risk: {analysis.overall_risk_level || "Moderate"}
                </span>
                <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-cream-200 text-navy-800">
                  {activeDoc.page_count} page{activeDoc.page_count > 1 ? "s" : ""} • {activeDoc.ocr_engine}
                </span>
                <span
                  className={`text-xs font-semibold px-2.5 py-1 rounded-full ${
                    activeDoc.analysis_mode === "llm" ? "bg-emerald-100 text-emerald-800" : "bg-gold-100 text-gold-700"
                  }`}
                >
                  {activeDoc.analysis_mode === "llm" ? "LLM Powered" : "Demo Mode (Local NLP)"}
                </span>
              </div>
              <h1 className="font-serif text-2xl sm:text-3xl font-bold text-navy-900 truncate">
                {activeDoc.original_filename}
              </h1>
            </div>

            <div className="flex flex-wrap items-center gap-2.5 shrink-0">
              <button
                onClick={copySimplifiedText}
                className="px-3.5 py-2 rounded-xl text-sm font-semibold bg-cream-100 border border-cream-300 hover:bg-cream-200 text-navy-900 flex items-center gap-1.5 transition"
              >
                <Icon name={copiedToast ? "check" : "copy"} className="w-4 h-4 text-gold-700" />
                {copiedToast ? "Copied!" : "Copy Text"}
              </button>
              <a
                href={`/api/documents/${activeDoc.id}/report`}
                className="btn-navy px-4 py-2 rounded-xl text-sm font-semibold flex items-center gap-1.5"
              >
                <Icon name="download" className="w-4 h-4 text-gold-400" />
                Download PDF
              </a>
              <button
                onClick={() => { setSelectedFile(null); setView("analyze"); }}
                className="btn-gold-outline px-3.5 py-2 rounded-xl text-sm font-semibold"
              >
                New Upload
              </button>
              <button
                onClick={() => setDeleteTarget(activeDoc)}
                className="p-2 rounded-xl text-red-700 bg-red-50 border border-red-200 hover:bg-red-100 transition"
                title="Delete document securely"
              >
                <Icon name="trash" className="w-4 h-4" />
              </button>
            </div>
          </div>

          {analysis.mode_notice && (
            <div className="mt-4 p-3 rounded-xl bg-cream-100 border border-cream-300 text-xs text-navy-800 flex items-start gap-2">
              <Icon name="info" className="w-4 h-4 text-gold-700 shrink-0 mt-0.5" />
              <span>{analysis.mode_notice}</span>
            </div>
          )}
        </div>

        {/* Overview Card */}
        <div className="rounded-2xl bg-gradient-to-r from-navy-900 to-navy-800 text-white p-6 shadow-lg">
          <div className="flex items-center gap-2 text-xs uppercase tracking-[0.16em] text-gold-400 font-bold mb-2">
            <Icon name="sparkles" className="w-4 h-4" /> Plain-Language Document Overview
          </div>
          <p className="text-[15.5px] leading-relaxed text-cream-100">{analysis.document_overview}</p>
        </div>

        {/* Selected Legal Term Tooltip Banner */}
        {selectedTerm && (
          <div className="legal-card p-4 border-gold-400 bg-gold-100/70 flex items-start justify-between gap-4 animate-fade-up">
            <div>
              <div className="flex items-center gap-2">
                <span className="font-serif font-bold text-navy-900 text-lg">{selectedTerm.term}</span>
                <span className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full ${severityBadgeStyle(selectedTerm.severity)}`}>
                  {selectedTerm.severity || "term"} attention
                </span>
              </div>
              <p className="text-sm text-navy-900 mt-1">{selectedTerm.plain_definition}</p>
            </div>
            <button onClick={() => setSelectedTerm(null)} className="p-1 rounded-lg hover:bg-gold-200/70 text-navy-800">
              <Icon name="x" className="w-4 h-4" />
            </button>
          </div>
        )}

        {/* Section A & Section B Side-by-Side */}
        <div className="grid lg:grid-cols-2 gap-6 items-start">
          {/* Section A: Original Legal Text */}
          <section className="legal-card overflow-hidden">
            <div className="bg-cream-200/80 border-b border-cream-300 px-6 py-4 flex items-center justify-between gap-2">
              <div>
                <span className="text-[10px] font-bold uppercase tracking-[0.18em] text-navy-700/70">Section A</span>
                <h2 className="font-serif text-xl font-bold text-navy-900">Original Legal Text</h2>
              </div>
              <span className="text-[11px] font-semibold text-navy-700 bg-white px-2.5 py-1 rounded-full border border-cream-300">
                Click highlighted terms
              </span>
            </div>

            <div className="p-6 max-h-[680px] overflow-y-auto thin-scroll space-y-5">
              {(activeDoc.pages || []).map((p) => (
                <div key={p.page_number} className="space-y-2">
                  <div className="text-[11px] font-bold uppercase tracking-wider text-gold-700 border-b border-cream-200 pb-1">
                    Page {p.page_number}
                  </div>
                  <div className="bg-cream-50 p-4 rounded-xl border border-cream-200">
                    <HighlightedLegalText
                      text={p.text}
                      terms={legalTerms}
                      onSelectTerm={(meta) => setSelectedTerm(meta)}
                    />
                  </div>
                </div>
              ))}
            </div>
          </section>

          {/* Section B: Simple Explanation */}
          <section className="legal-card overflow-hidden">
            <div className="bg-navy-900 border-b border-navy-800 px-6 py-4 flex items-center justify-between gap-2 text-white">
              <div>
                <span className="text-[10px] font-bold uppercase tracking-[0.18em] text-gold-400">Section B</span>
                <h2 className="font-serif text-xl font-bold">Simple Explanation</h2>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {analysis.verification_summary && (
                  <span className="text-[11px] font-semibold text-emerald-200 bg-emerald-500/20 border border-emerald-400/30 px-2.5 py-1 rounded-full">
                    {analysis.verification_summary.verified_clauses}/{analysis.verification_summary.total_clauses} verified
                  </span>
                )}
                <span className="text-[11px] font-semibold text-gold-200 bg-white/10 px-2.5 py-1 rounded-full">
                  {clauses.length} clause{clauses.length === 1 ? "" : "s"}
                </span>
              </div>
            </div>

            <div className="p-6 max-h-[680px] overflow-y-auto thin-scroll space-y-5">
              {clauses.length === 0 ? (
                <p className="text-sm text-navy-700/75">No individual clauses could be segmented.</p>
              ) : (
                clauses.map((c, idx) => {
                  const ver = c.verification || null;
                  const isVerified = ver && ver.status === "verified";
                  return (
                    <div key={idx} className="p-4 rounded-xl border border-cream-200 bg-white hover:border-gold-400 transition space-y-3">
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <h3 className="font-serif font-bold text-navy-900 text-[15.5px]">
                          {c.section_ref} — {c.title}
                        </h3>
                        <div className="flex flex-wrap items-center gap-1.5 shrink-0">
                          <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-cream-200 text-navy-800">
                            Page {c.page_range || c.page_number}
                          </span>
                          {ver && (
                            <span
                              className={`text-[10px] font-bold px-2 py-0.5 rounded-full flex items-center gap-1 ${
                                isVerified
                                  ? "bg-emerald-100 text-emerald-800"
                                  : "bg-amber-100 text-amber-800"
                              }`}
                            >
                              <Icon name={isVerified ? "shield" : "alert"} className="w-3 h-3" />
                              {isVerified ? `Verified ${ver.passed_count}/${ver.total_checks}` : `Review ${ver.passed_count}/${ver.total_checks}`}
                            </span>
                          )}
                        </div>
                      </div>

                      {/* Responsible Parties */}
                      {(c.responsible_parties || []).length > 0 && (
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="text-[10px] font-bold uppercase tracking-wider text-navy-700/70">Responsible Party:</span>
                          {c.responsible_parties.map((rp, rpi) => (
                            <span key={rpi} className="text-[11px] font-semibold px-2 py-0.5 rounded-md bg-gold-100 text-gold-700 border border-gold-200">
                              {rp}
                            </span>
                          ))}
                        </div>
                      )}

                      {/* Plain-English Explanation (AI Interpretation) */}
                      <div className="bg-emerald-50/70 border-l-4 border-emerald-600 p-3 rounded-r-lg space-y-1.5">
                        <div className="text-[10px] font-bold uppercase tracking-wider text-emerald-800">
                          Plain-English Explanation (AI Interpretation)
                        </div>
                        <p className="text-[14px] leading-relaxed text-emerald-950 whitespace-pre-line">
                          {c.simple_explanation}
                        </p>
                      </div>

                      {/* Document Facts (Verbatim) */}
                      {(c.factual_elements || []).length > 0 && (
                        <div className="bg-navy-100/50 border border-navy-100 rounded-lg p-2.5 space-y-1">
                          <div className="text-[10px] font-bold uppercase tracking-wider text-navy-800">
                            Document Facts (Extracted Verbatim)
                          </div>
                          <div className="flex flex-wrap gap-1.5">
                            {c.factual_elements.slice(0, 8).map((f, fi) => (
                              <span key={fi} className="text-[11px] bg-white border border-cream-300 text-navy-800 px-2 py-0.5 rounded">
                                {f}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Legal Distinctions */}
                      {(c.legal_distinctions || []).length > 0 && (
                        <div className="bg-amber-50/80 border border-amber-200 rounded-lg p-2.5 space-y-1">
                          <div className="text-[10px] font-bold uppercase tracking-wider text-amber-900">
                            Key Legal Term Distinctions
                          </div>
                          {c.legal_distinctions.map((d, di) => (
                            <p key={di} className="text-xs text-amber-950 leading-relaxed">
                              <strong>{d.term}:</strong> {d.distinction}
                            </p>
                          ))}
                        </div>
                      )}

                      {/* Verification Checklist + Subclauses + Original Quote */}
                      <div className="flex flex-col gap-1.5 pt-1 text-xs text-navy-700/85">
                        {ver && (ver.checks || []).length > 0 && (
                          <details>
                            <summary className="cursor-pointer font-semibold text-navy-700 hover:text-gold-700">
                              View clause verification ({ver.passed_count}/{ver.total_checks} passed)
                            </summary>
                            <ul className="mt-1.5 p-2.5 rounded-lg bg-cream-50 border border-cream-200 space-y-1">
                              {ver.checks.map((ch, ci) => (
                                <li key={ci} className="flex items-start gap-2">
                                  <span className={ch.passed ? "text-emerald-700 font-bold" : "text-amber-700 font-bold"}>
                                    {ch.passed ? "✓" : "!"}
                                  </span>
                                  <span>
                                    <strong>{ch.label}:</strong> {ch.note}
                                  </span>
                                </li>
                              ))}
                            </ul>
                          </details>
                        )}
                        <details>
                          <summary className="cursor-pointer font-semibold text-navy-700 hover:text-gold-700">
                            View original reference quote (verbatim)
                          </summary>
                          <p className="mt-1.5 p-2.5 rounded-lg bg-cream-50 border border-cream-200 italic leading-relaxed">
                            “{c.original_text}”
                          </p>
                        </details>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </section>
        </div>

        {/* Structured Insights Tabs */}
        <section className="legal-card p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <span className="text-[10px] font-bold uppercase tracking-[0.18em] text-gold-700">Key Findings</span>
              <h2 className="font-serif text-2xl font-bold text-navy-900">Important Conditions, Risks &amp; Dates</h2>
            </div>
          </div>

          <div className="flex flex-wrap gap-2 border-b border-cream-200 pb-3">
            {insightTabs.map((t) => {
              const active = t.id === activeInsightTab;
              return (
                <button
                  key={t.id}
                  onClick={() => setActiveInsightTab(t.id)}
                  className={`px-3.5 py-2 rounded-xl text-sm font-semibold flex items-center gap-2 transition ${
                    active
                      ? "bg-navy-900 text-white shadow-sm"
                      : "bg-cream-100 text-navy-800 hover:bg-cream-200"
                  }`}
                >
                  <Icon name={t.icon} className={`w-4 h-4 ${active ? "text-gold-400" : "text-gold-700"}`} />
                  <span>{t.label}</span>
                  <span className={`text-[11px] px-1.5 py-0.5 rounded-full ${active ? "bg-white/20 text-white" : "bg-white text-navy-700"}`}>
                    {t.items.length}
                  </span>
                </button>
              );
            })}
          </div>

          {currentTab.items.length === 0 ? (
            <div className="p-6 rounded-xl bg-cream-50 border border-cream-200 text-sm text-navy-700/80 text-center">
              No explicit entries were identified under <strong>{currentTab.label}</strong> in the extracted text.
            </div>
          ) : (
            <div className="grid md:grid-cols-2 gap-4">
              {currentTab.items.map((item, i) => (
                <div key={i} className="p-4 rounded-xl border border-cream-200 bg-cream-50/70 space-y-1.5">
                  <div className="flex items-start justify-between gap-2">
                    <h4 className="font-semibold text-navy-900 text-[15px]">{item.title}</h4>
                    {item.severity && (
                      <span className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full shrink-0 ${severityBadgeStyle(item.severity)}`}>
                        {item.severity}
                      </span>
                    )}
                  </div>
                  <p className="text-sm text-navy-800/85 leading-relaxed">{item.explanation}</p>
                  {item.reference && (
                    <div className="text-[11px] font-semibold text-gold-700 pt-1">
                      Ref: {item.reference}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* Uncertainties & Glossary */}
          {(analysis.uncertainties || []).length > 0 && (
            <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 space-y-1.5">
              <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-900">
                <Icon name="alert" className="w-4 h-4" /> Uncertainties &amp; Verification Notes
              </div>
              <ul className="list-disc pl-5 text-sm text-amber-950/90 space-y-1">
                {analysis.uncertainties.map((u, idx) => <li key={idx}>{u}</li>)}
              </ul>
            </div>
          )}
        </section>

        {/* Legal Terminology Glossary */}
        {legalTerms.length > 0 && (
          <section className="legal-card p-6 space-y-4">
            <div>
              <span className="text-[10px] font-bold uppercase tracking-[0.18em] text-gold-700">Glossary</span>
              <h2 className="font-serif text-xl font-bold text-navy-900">Legal Terms Found in This Document</h2>
            </div>
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {legalTerms.map((t, i) => (
                <div key={i} className="p-3.5 rounded-xl border border-cream-200 bg-cream-50">
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className="font-semibold text-navy-900 text-sm">{t.term}</span>
                    <span className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full ${severityBadgeStyle(t.severity)}`}>
                      {t.severity}
                    </span>
                  </div>
                  <p className="text-xs text-navy-700/85 leading-relaxed">{t.plain_definition}</p>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Section C: AI Legal Assistant Chatbot (RAG) */}
        <section className="legal-card overflow-hidden">
          <div className="bg-navy-900 text-white px-6 py-5 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gold-500/20 text-gold-400 flex items-center justify-center">
                <Icon name="chat" className="w-5 h-5" />
              </div>
              <div>
                <h2 className="font-serif text-xl font-bold">AI Legal Assistant Chatbot</h2>
                <p className="text-xs text-cream-200/80">
                  Grounded via RAG ({activeDoc.rag_index?.backend || "Sentence Transformers Vector Search"}) — every answer cites your document.
                </p>
              </div>
            </div>
            <span className="text-[11px] font-semibold px-3 py-1 rounded-full bg-white/10 text-gold-300">
              Never Invents Clauses
            </span>
          </div>

          <div className="p-6 space-y-5 bg-cream-50/50">
            {/* Suggested Questions */}
            <div className="flex flex-wrap gap-2">
              {SUGGESTED_QUESTIONS.map((q) => (
                <button
                  key={q}
                  type="button"
                  disabled={chatBusy}
                  onClick={() => sendQuestion(q)}
                  className="text-xs font-semibold px-3.5 py-2 rounded-full bg-white border border-cream-300 text-navy-800 hover:border-gold-500 hover:bg-gold-100 transition"
                >
                  {q}
                </button>
              ))}
            </div>

            {/* Chat Thread */}
            <div className="space-y-4 max-h-[440px] overflow-y-auto thin-scroll pr-1">
              {chatMessages.length === 0 && (
                <div className="p-8 rounded-2xl bg-white border border-dashed border-cream-300 text-center text-sm text-navy-700/75">
                  Ask anything about <strong>{activeDoc.original_filename}</strong>. I will retrieve the exact relevant section and cite page numbers. If your document doesn’t mention it, I’ll tell you honestly.
                </div>
              )}

              {chatMessages.map((m) => (
                <div key={m.id} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                  <div
                    className={`max-w-[85%] rounded-2xl p-4 shadow-sm ${
                      m.role === "user"
                        ? "bg-navy-900 text-white rounded-br-sm"
                        : "bg-white border border-cream-300 text-navy-900 rounded-bl-sm"
                    }`}
                  >
                    {m.role === "assistant" && (
                      <div className="flex items-center gap-2 mb-2">
                        <span className="text-[11px] font-bold uppercase tracking-wider text-gold-700">LegalEase Assistant</span>
                        <span
                          className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                            m.grounded ? "bg-emerald-50 text-emerald-700" : "bg-amber-100 text-amber-800"
                          }`}
                        >
                          {m.grounded ? "Document Grounded" : "Not Stated in Document"}
                        </span>
                      </div>
                    )}
                    {m.role === "user" ? (
                      <p className="text-[14.5px] leading-relaxed">{m.content}</p>
                    ) : (
                      <ChatMessageText text={m.content} />
                    )}

                    {/* Citations */}
                    {m.role === "assistant" && (m.citations || []).length > 0 && (
                      <div className="mt-3 pt-3 border-t border-cream-200 space-y-2">
                        <div className="text-[11px] font-bold uppercase tracking-wider text-navy-700/70">
                          Document References
                        </div>
                        <div className="grid gap-2">
                          {m.citations.map((c, ci) => (
                            <div key={ci} className="p-2.5 rounded-lg bg-cream-50 border border-cream-200 text-xs">
                              <div className="flex items-center justify-between gap-2 font-semibold text-navy-900">
                                <span>{c.section_ref} • Page {c.page_number}</span>
                                <span className="text-[10px] text-gold-700">Relevance {(c.score * 100).toFixed(0)}%</span>
                              </div>
                              <p className="text-navy-700/80 mt-1 italic line-clamp-2">“{c.excerpt}”</p>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ))}

              {chatBusy && (
                <div className="flex justify-start">
                  <div className="bg-white border border-cream-300 rounded-2xl px-4 py-3 flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-gold-500 typing-dot" />
                    <span className="w-2 h-2 rounded-full bg-gold-500 typing-dot" />
                    <span className="w-2 h-2 rounded-full bg-gold-500 typing-dot" />
                    <span className="text-xs text-navy-700/70 ml-2">Searching document sections...</span>
                  </div>
                </div>
              )}
              <div ref={chatEndRef} />
            </div>

            {/* Chat Input */}
            <form
              onSubmit={(e) => { e.preventDefault(); sendQuestion(); }}
              className="flex items-center gap-2.5 pt-2"
            >
              <input
                type="text"
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                disabled={chatBusy}
                placeholder="Ask a question about this document (e.g., What is my notice period?)..."
                className="flex-1 px-4 py-3 rounded-xl border border-cream-300 bg-white focus:outline-none focus:ring-2 focus:ring-gold-400 text-sm"
              />
              <button
                type="submit"
                disabled={chatBusy || !chatInput.trim()}
                className="btn-navy px-5 py-3 rounded-xl font-semibold text-sm flex items-center gap-2 shrink-0"
              >
                <Icon name="send" className="w-4 h-4 text-gold-400" />
                <span className="hidden sm:inline">Ask</span>
              </button>
            </form>
          </div>
        </section>

        {/* Mandatory Disclaimer */}
        <div className="p-4 rounded-2xl bg-gold-100 border border-gold-200 text-xs sm:text-sm text-navy-900 flex items-start gap-3">
          <Icon name="shield" className="w-5 h-5 text-gold-700 shrink-0 mt-0.5" />
          <div>
            <strong>Disclaimer:</strong> {DISCLAIMER_TEXT}
          </div>
        </div>
      </main>
    );
  };

  /* ------------------ History View ------------------ */
  const renderHistory = () => (
    <main className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-12 animate-fade-up space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-[0.2em] text-gold-700">Saved Analyses</span>
          <h1 className="font-serif text-3xl sm:text-4xl font-bold text-navy-900 mt-1">
            Document Analysis History
          </h1>
        </div>
        <button onClick={() => setView("analyze")} className="btn-navy px-5 py-2.5 rounded-xl text-sm font-semibold flex items-center gap-2">
          <Icon name="upload" className="w-4 h-4 text-gold-400" /> Analyze New Document
        </button>
      </div>

      {loadingHistory ? (
        <div className="legal-card p-12 text-center text-navy-700">Loading your document history...</div>
      ) : history.length === 0 ? (
        <div className="legal-card p-14 text-center space-y-4">
          <div className="w-14 h-14 mx-auto rounded-2xl bg-cream-200 text-navy-700 flex items-center justify-center">
            <Icon name="file" className="w-7 h-7" />
          </div>
          <h3 className="font-serif text-xl font-bold text-navy-900">No documents analyzed yet</h3>
          <p className="text-sm text-navy-700/75 max-w-md mx-auto">
            Upload a legal document image or PDF — or try one of our sample leases — to see it saved here.
          </p>
          <button onClick={() => setView("analyze")} className="btn-navy px-6 py-3 rounded-xl text-sm font-semibold">
            Analyze My Document
          </button>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 gap-5">
          {history.map((d) => (
            <div key={d.id} className="legal-card legal-card-hover p-5 flex flex-col justify-between gap-4">
              <div className="space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-[11px] font-bold uppercase tracking-wide px-2.5 py-0.5 rounded-full bg-navy-900 text-gold-400">
                    {d.document_type}
                  </span>
                  <span className={`text-[11px] font-semibold px-2.5 py-0.5 rounded-full border ${riskBadgeStyle(d.risk_level)}`}>
                    {d.risk_level}
                  </span>
                </div>
                <h3 className="font-serif text-lg font-bold text-navy-900 truncate">{d.original_filename}</h3>
                <p className="text-xs text-navy-700/80 line-clamp-2 leading-relaxed">{d.summary}</p>
                <div className="flex flex-wrap gap-3 text-[11px] font-medium text-navy-700/70 pt-1">
                  <span>{d.page_count} page{d.page_count > 1 ? "s" : ""}</span>
                  <span>• {d.clause_count} clauses</span>
                  <span>• {d.key_term_count} terms</span>
                  <span>• {formatDate(d.created_at)}</span>
                </div>
              </div>

              <div className="flex items-center justify-between gap-2 pt-3 border-t border-cream-200">
                <button
                  onClick={() => openDocument(d.id)}
                  className="btn-navy px-4 py-2 rounded-xl text-xs font-semibold flex items-center gap-1.5"
                >
                  Open Analysis <Icon name="arrow-right" className="w-3.5 h-3.5" />
                </button>
                <div className="flex items-center gap-2">
                  <a
                    href={`/api/documents/${d.id}/report`}
                    className="p-2 rounded-xl bg-cream-100 border border-cream-300 text-navy-900 hover:bg-cream-200"
                    title="Download PDF report"
                  >
                    <Icon name="download" className="w-4 h-4" />
                  </a>
                  <button
                    onClick={() => setDeleteTarget(d)}
                    className="p-2 rounded-xl bg-red-50 border border-red-200 text-red-700 hover:bg-red-100"
                    title="Delete document"
                  >
                    <Icon name="trash" className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </main>
  );

  /* ------------------ Footer ------------------ */
  const renderFooter = () => (
    <footer className="border-t border-cream-300 bg-cream-50 mt-auto">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-4">
        <div className="p-4 rounded-xl bg-cream-200/70 border border-cream-300 text-xs text-navy-800 leading-relaxed flex items-start gap-2.5">
          <Icon name="info" className="w-4 h-4 text-gold-700 shrink-0 mt-0.5" />
          <span>{DISCLAIMER_TEXT}</span>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-navy-700/75">
          <div className="flex items-center gap-2 font-serif font-bold text-navy-900 text-sm">
            <Icon name="scale" className="w-4 h-4 text-gold-600" />
            LegalEase AI
          </div>
          <div>© {new Date().getFullYear()} LegalEase AI — Intelligent Legal Document Translator</div>
        </div>
      </div>
    </footer>
  );

  return (
    <div className="min-h-screen flex flex-col">
      {renderNavbar()}
      {view === "home" && renderHome()}
      {view === "analyze" && renderAnalyze()}
      {view === "results" && renderResults()}
      {view === "history" && renderHistory()}
      {renderFooter()}

      <AuthModal
        open={authModal.open}
        initialMode={authModal.mode}
        onClose={() => setAuthModal({ ...authModal, open: false })}
        onSuccess={handleAuthSuccess}
      />

      <ConfirmModal
        open={Boolean(deleteTarget)}
        title="Delete this document?"
        message={`This will permanently remove "${deleteTarget?.original_filename || ""}", its extracted text, RAG vector index, and chat history from storage.`}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={confirmDelete}
        busy={deleting}
      />
    </div>
  );
}

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(<App />);
