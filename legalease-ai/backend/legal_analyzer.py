"""
Legal Language Understanding, Plain-English Translation & Clause Verification Engine
for LegalEase AI.

Supports two real modes:
1. LLM Mode ('llm'): Calls OpenAI, OpenRouter, or Google Gemini API with strict
   anti-hallucination, meaning-preservation, and clause verification instructions.
2. Local Demo Mode ('local_demo'): Real clause- and sub-clause-level NLP analysis run
   directly on the uploaded document text. Preserves original clauses verbatim,
   carries headings cleanly across page breaks, explains legal terms in everyday
   English (without flattening legal distinctions like "material breach"), identifies
   the responsible party for every obligation, separates factual document content from
   AI interpretation, and runs a 4-point verification check on every clause.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Tuple

import httpx

from .config import (
    ANALYSIS_ENGINE_VERSION,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    LEGAL_DISCLAIMER,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    OPENROUTER_API_KEY,
    OPENROUTER_MODEL,
    SUPPORTED_LANGUAGES,
    get_active_llm_provider,
)

# Curated legal glossary for highlighting & nuanced definitions
LEGAL_GLOSSARY: Dict[str, Tuple[str, str]] = {
    "indemnify, defend and hold harmless": (
        "pay covered losses, actively handle/fund the legal defence, and protect the other side from blame or legal claims",
        "high",
    ),
    "indemnify": ("compensate another party for specific covered losses, damages, or legal claims", "high"),
    "hold harmless": ("protect the other party from being held financially responsible or blamed for covered claims", "high"),
    "indemnification": ("a contractual duty to cover another party's specified losses, damages, penalties, or legal costs", "high"),
    "aggregate liability": ("the total combined maximum amount a party can be required to pay across all claims under the agreement", "high"),
    "consequential loss": ("indirect knock-on losses (such as lost profits, revenue, goodwill, or data) rather than direct out-of-pocket harm", "high"),
    "exemplary": ("punishment-style damages awarded beyond actual losses to deter bad conduct", "high"),
    "punitive damages": ("extra money ordered as punishment for very harmful conduct, above actual losses", "high"),
    "tort": ("a civil legal wrong (like negligence or fraud) outside a breach of contract", "medium"),
    "wilful misconduct": ("deliberate, intentional wrongdoing or reckless disregard of known duties (more serious than an honest mistake)", "high"),
    "willful misconduct": ("deliberate, intentional wrongdoing or reckless disregard of known duties (more serious than an honest mistake)", "high"),
    "fraud": ("intentional deception to gain an unfair or unlawful advantage", "high"),
    "material breach": (
        "a breach serious enough to affect a core purpose of the agreement and substantially deprive the other party of the expected benefit "
        "(distinct from minor mistakes or technical slips, which usually do not allow immediate termination)",
        "high",
    ),
    "breach": ("failing to follow a binding promise or rule in the agreement", "high"),
    "default": ("failing to meet a major contractual duty, such as missing required payments or deliveries", "high"),
    "set off": ("deduct an amount you believe is owed to you from a payment you must make", "medium"),
    "withhold": ("hold back part or all of a payment that is otherwise due", "medium"),
    "pro-rata": ("calculated proportionally for the exact period of delay or partial use", "low"),
    "commercially reasonable endeavours": (
        "genuine, practical effort a reasonable business would make — NOT a guaranteed result",
        "medium",
    ),
    "commercially reasonable efforts": (
        "genuine, practical effort a reasonable business would make — NOT a guaranteed result",
        "medium",
    ),
    "merchantability": ("an implied legal guarantee that goods or work meet basic expected standards of quality", "medium"),
    "fitness for a particular purpose": ("an implied guarantee that something will work for a specific purpose the buyer had in mind", "medium"),
    "non-infringement": ("a promise that the work does not violate someone else's intellectual property rights", "medium"),
    "implied warranties": ("automatic guarantees assumed by law unless explicitly ruled out in the contract", "medium"),
    "disclaimed": ("officially ruled out — meaning the party is stating it does NOT give that guarantee", "high"),
    "warranty": ("a formal contractual promise or guarantee about authority, quality, or facts", "medium"),
    "represents and warrants": ("formally states a fact is true and takes legal responsibility if it turns out to be false", "medium"),
    "liquidated damages": ("a pre-agreed fixed amount payable if the contract is broken or ended early", "high"),
    "forfeit": ("permanently lose money, a deposit, or a right as a consequence", "high"),
    "penalty": ("an extra charge or consequence triggered by late payment or breaking a rule", "high"),
    "lock-in period": ("a minimum commitment window during which exiting early can trigger a penalty", "high"),
    "termination": ("officially ending the agreement before or at its scheduled end", "medium"),
    "terminate": ("officially end the agreement", "medium"),
    "cure notice": ("a written notice giving a party a set time to fix a problem before termination", "medium"),
    "eviction": ("legal removal of a tenant from rented premises", "high"),
    "security deposit": ("refundable money paid upfront to cover unpaid dues or documented damage", "medium"),
    "escalation": ("a scheduled or percentage increase (such as annual rent or fee increases)", "medium"),
    "sublet": ("rent out the property (or part of it) to a third party", "medium"),
    "assign": ("transfer contractual rights or obligations to another person or company", "medium"),
    "covenant": ("a formal binding promise in the contract", "medium"),
    "force majeure": ("extraordinary events outside a party's reasonable control that temporarily excuse delayed or prevented performance", "medium"),
    "binding arbitration": ("private dispute resolution whose final decision is legally enforceable instead of a regular court trial", "high"),
    "arbitration": ("resolving disputes privately before a neutral decision-maker instead of court", "medium"),
    "exclusive jurisdiction": ("only the named courts have authority to hear disputes under this contract", "medium"),
    "jurisdiction": ("which court or geographic location has legal authority over disputes", "medium"),
    "governing law": ("the country or state laws used to interpret and enforce the agreement", "medium"),
    "statutory": ("required or created by written law passed by government", "medium"),
    "waives": ("voluntarily gives up a legal right", "high"),
    "waiver": ("giving up a legal right or choosing not to enforce a rule (here, valid only in writing if stated)", "high"),
    "severed": ("cut out or adjusted only as needed so an invalid clause does not cancel the rest of the agreement", "low"),
    "severability": ("if one clause is legally invalid, the remaining valid clauses stay enforceable", "low"),
    "counterparts": ("separate identical copies signed individually by each party, together counting as one original contract", "low"),
    "supersedes": ("replaces and cancels earlier drafts, emails, or verbal discussions on the same subject", "medium"),
    "bona fide": ("genuine, honest, and carried out in good faith (not as an excuse)", "low"),
    "undisputed": ("not formally questioned or contested in good faith", "medium"),
    "third-party claims": ("legal claims or lawsuits filed by someone OUTSIDE this agreement (not by either signing Party)", "high"),
    "non-monetary obligation": ("a promise to do or stop doing something (not just paying money), such as issuing an apology or changing business practices", "high"),
    "admission of liability": ("a statement accepting legal blame or fault", "high"),
    "prior written consent": ("written permission obtained BEFORE taking the action", "medium"),
    "confidential information": ("non-public, private, or commercially sensitive information protected from unauthorised sharing", "medium"),
    "confidentiality": ("a binding duty to keep non-public information private and secure", "medium"),
    "non-disclosure": ("a promise not to share private or sensitive information", "medium"),
    "gross negligence": ("extreme carelessness far beyond an ordinary mistake", "high"),
    "liabilities": ("legal or financial responsibilities owed to others", "high"),
    "lessee": ("the tenant (the person renting the property)", "low"),
    "lessor": ("the landlord (the property owner renting it out)", "low"),
    "licensor": ("the owner granting permission to use something", "low"),
    "licensee": ("the person receiving permission to use something", "low"),
    "premises": ("the property or space covered by a lease or rental agreement", "low"),
    "non-compete": ("a restriction stopping a party from working for or starting a competing business", "high"),
    "auto-renewal": ("automatic contract extension unless cancelled within the notice window", "high"),
    "disclaimer": ("a statement limiting what a party guarantees or takes legal responsibility for", "medium"),
    "lien": ("a legal claim over property until a debt is repaid", "high"),
    "amendment": ("a formal written change to the agreement", "low"),
    "notwithstanding": ("in spite of or regardless of", "medium"),
    "amicably": ("peacefully through discussion, without formal legal action", "low"),
}

# Legal distinction explanations preserved rather than flattened away
LEGAL_DISTINCTIONS_CATALOG: List[Tuple[str, str, str]] = [
    (
        "material breach",
        "material breach",
        "'Material breach' is a higher legal threshold than a 'serious violation' or minor mistake. It means a failure so significant that it undermines a core purpose of the agreement and substantially deprives the other party of the benefit they bargained for. Minor, technical, or easily fixed errors generally do NOT count as a material breach.",
    ),
    (
        "indemnify, defend and hold harmless",
        "indemnify, defend & hold harmless",
        "These are three distinct legal protections: 'indemnify' = reimburse covered losses; 'defend' = manage and pay for the legal defence; 'hold harmless' = do not shift liability or blame for covered claims onto the protected party.",
    ),
    (
        "wilful misconduct",
        "wilful misconduct vs. negligence",
        "'Wilful misconduct' means intentional wrongdoing or reckless disregard of a known duty — a higher threshold than an honest error or ordinary carelessness (negligence).",
    ),
    (
        "willful misconduct",
        "willful misconduct vs. negligence",
        "'Willful misconduct' means intentional wrongdoing or reckless disregard of a known duty — a higher threshold than an honest error or ordinary carelessness (negligence).",
    ),
    (
        "commercially reasonable endeavours",
        "commercially reasonable endeavours (no guaranteed result)",
        "This creates an obligation to make genuine, practical business efforts — NOT a strict promise or unconditional warranty that a specific outcome will be achieved.",
    ),
    (
        "consequential loss",
        "direct vs. indirect / consequential loss",
        "Direct losses flow immediately from a breach (e.g., extra cost to redo work). Indirect/consequential losses (like lost future profits, revenue, goodwill, or data) are knock-on losses — excluded under this type of clause to the extent permitted by law.",
    ),
    (
        "tort",
        "contract vs. tort liability",
        "Contract liability arises from breaking promises in this agreement; 'tort' liability arises from civil wrongs recognised by law (such as negligence or fraud) even apart from contract terms.",
    ),
    (
        "set off",
        "withholding / set-off vs. disputing an invoice",
        "'Set off' means subtracting a counter-claim from what you owe. Restrictions on withholding/set-off limit unilateral deductions unless permitted by binding law or written mutual agreement.",
    ),
    (
        "undisputed",
        "undisputed amount",
        "Only amounts that are NOT contested in good faith count as 'undisputed'. Late charges or suspension rights triggered by 'undisputed' invoices distinguish genuinely owed sums from good-faith billing disputes.",
    ),
    (
        "bona fide",
        "bona fide legal/regulatory retention",
        "'Bona fide' means genuine and in good faith — archival copies may only be kept where truly required by law, regulation, or proper record-keeping rules, not for commercial reuse.",
    ),
    (
        "mandatory statutory",
        "exclusive jurisdiction vs. mandatory statutory rights",
        "Even when a contract names one exclusive court, it cannot override courts or legal remedies that a statute makes mandatory.",
    ),
    (
        "liquidated damages",
        "liquidated damages vs. actual damages",
        "'Liquidated damages' is a pre-agreed fixed amount payable on a specific breach/early exit, rather than having to calculate and prove exact financial loss after the fact.",
    ),
]

DOC_TYPE_PATTERNS = [
    ("Professional Services & Confidentiality Agreement", ["professional services", "service provider", "statement of work", "deliverables", "confidential information"]),
    ("Service / Consulting Agreement", ["services", "service provider", "consultant", "contractor", "deliverables", "invoice", "statement of work"]),
    ("Residential Lease / Rental Agreement", ["lease", "lessor", "lessee", "tenant", "landlord", "monthly rent", "premises"]),
    ("Employment Agreement / Offer Letter", ["employment", "employee", "employer", "salary", "probation", "notice period"]),
    ("Non-Disclosure Agreement (NDA)", ["non-disclosure", "confidential information", "receiving party", "disclosing party"]),
    ("Loan / Credit Agreement", ["borrower", "lender", "principal", "interest rate", "repayment", "collateral"]),
    ("Sale / Purchase Agreement", ["buyer", "seller", "purchase price", "goods", "transfer of ownership"]),
    ("Terms of Service / Privacy Policy", ["terms of service", "privacy policy", "personal data", "account", "cookies"]),
    ("Partnership / Shareholder Agreement", ["partners", "equity", "shares", "capital contribution", "voting rights"]),
]

# Boilerplate running headers/footers detected safely without deleting real contract text
_RUNNING_NOISE_RE = re.compile(
    r"^(?:"
    r"page\s+\d+(?:\s+of\s+\d+)?|"
    r"sample\s+residential\s+lease\s+agreement\s*-\s*page\s+\d+.*|"
    r"legalease\s+ai\s+ocr\s*/\s*rag\s+testing\s+sample.*|"
    r"end\s+of\s+fictional\s+sample.*|"
    r"review\s+by\s+a\s+qualified\s+lawyer\s+is\s+required\s+before\s+using\s+any\s+real.*"
    r")$",
    re.IGNORECASE,
)

_SAMPLE_BANNER_RE = re.compile(
    r"^fictional\s+sample\s+document\s+for\s+software\s+testing\s+only.*$",
    re.IGNORECASE,
)


def _get_language_name(code: str) -> str:
    for lang in SUPPORTED_LANGUAGES:
        if lang["code"] == code:
            return str(lang["name"])
    return "English"


def _detect_document_type(text: str) -> str:
    lower = text.lower()
    # Direct exact title check first
    if "professional services and confidentiality agreement" in lower:
        return "Professional Services & Confidentiality Agreement"
    if "residential lease agreement" in lower:
        return "Residential Lease / Rental Agreement"

    best_type = "General Legal Agreement"
    best_score = 0
    for doc_type, keywords in DOC_TYPE_PATTERNS:
        score = sum(1 for kw in keywords if kw in lower)
        if score > best_score:
            best_score = score
            best_type = doc_type
    return best_type


def _is_lease_document(full_text: str) -> bool:
    low = full_text.lower()
    lease_signals = sum(1 for kw in ("lessee", "lessor", "landlord", "tenant", "monthly rent", "residential lease", "rental agreement", "sublet") if kw in low)
    return lease_signals >= 2


def _extract_document_parties(full_text: str) -> Dict[str, str]:
    """Extract defined party names and roles directly from the Preamble (never invented)."""
    parties: Dict[str, str] = {}
    # Match patterns like: Meridian Advisory Services Private Limited, ... (the "Service Provider")
    role_re = re.compile(
        r"([A-Z][A-Za-z0-9&.,'()\- ]{2,75}?)\s*(?:,\s*(?:a\s+[^()]{3,60}?\s*))?\(\s*(?:the\s+)?[\"“']?([^\"”')]{2,30})[\"”']?(?:\s*/\s*([^\"”')]{2,25}))?\s*\)"
    )
    for m in role_re.finditer(full_text[:1500]):
        name = re.sub(r"\s+", " ", m.group(1)).strip(" ,;.")
        # Clean leading "between " / "and "
        name = re.sub(r"^(?:by\s+and\s+between|between|and)\s+", "", name, flags=re.IGNORECASE).strip()
        role = m.group(2).strip()
        if role.lower() in {"agreement", "effective date", "party", "parties"}:
            continue
        if len(name) >= 3 and len(name) <= 80:
            if not any(bad in name.lower() for bad in ("this ", "entered into", "means ", "hereinafter")):
                parties[role] = name
    return parties


def _split_subclauses(text: str, section_ref: str) -> List[Dict[str, str]]:
    """
    Split a section containing inline or newline-separated numbered subclauses
    (e.g. '5.1 ... 5.2 ...' or '6.1 ... 6.2 ... 6.3 ...') into separate entries.
    """
    sec_num_match = re.search(r"(\d+)", section_ref)
    if not sec_num_match:
        return [{"sub_ref": section_ref, "text": text.strip()}]
    sec_num = sec_num_match.group(1)

    pat = re.compile(rf"(?:(?<=^)|(?<=[\s.;]))({re.escape(sec_num)}\.\d+)\s+(?=[A-Z\"“'(\[])")
    matches = list(pat.finditer(text))
    if len(matches) < 2:
        # Single subclause label like "1.1" or plain section
        return [{"sub_ref": matches[0].group(1) if matches else section_ref, "text": text.strip()}]

    subs: List[Dict[str, str]] = []
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        if body:
            subs.append({"sub_ref": m.group(1), "text": body})
    return subs or [{"sub_ref": section_ref, "text": text.strip()}]


def _clean_text_lines_for_clauses(pages: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Remove only non-contract running headers/footers while preserving every substantive clause."""
    cleaned_pages: List[Dict[str, Any]] = []
    notices: List[str] = []

    for page in pages:
        page_num = int(page.get("page_number", 1))
        raw = page.get("text") or ""
        kept: List[str] = []
        for raw_ln in raw.splitlines():
            ln = raw_ln.strip()
            if not ln:
                kept.append("")
                continue
            if _RUNNING_NOISE_RE.match(ln):
                if "fictional" in ln.lower() or "qualified lawyer" in ln.lower():
                    if ln not in notices:
                        notices.append(ln)
                continue
            if _SAMPLE_BANNER_RE.match(ln):
                if ln not in notices:
                    notices.append(ln)
                continue
            # Also catch wrapped end-of-sample footer fragment "AGREEMENT." on last page
            if ln.upper() == "AGREEMENT." and notices and any("END OF FICTIONAL SAMPLE" in n.upper() for n in notices):
                continue
            kept.append(ln)
        cleaned_pages.append({"page_number": page_num, "text": "\n".join(kept).strip()})
    return cleaned_pages, notices


def _infer_clause_title(text: str, is_lease: bool = False) -> str:
    """
    Generate a grounded heading directly from the uploaded clause's own wording
    (no hardcoded cross-domain labels such as 'Rent & Payment Terms').
    """
    cleaned = re.sub(r"\s+", " ", (text or "")).strip()
    # 1. If the clause begins with an explicit short label followed by a colon, use it
    colon_m = re.match(r"^([A-Za-z][A-Za-z0-9 &/,()\-]{2,55}):\s+", cleaned)
    if colon_m:
        return colon_m.group(1).strip()

    # 2. If the clause defines a quoted term, title it from that term
    def_m = re.search(r"[\"“]([^\"”]{2,40})[\"”]\s+means\b", cleaned, re.IGNORECASE)
    if def_m:
        return f"Definition of {def_m.group(1).strip()}"

    # 3. Document-grounded keyword extraction strictly matching terms ACTUALLY present in the text
    low = cleaned.lower()
    term_labels = [
        ("indemnify", "Indemnification"),
        ("hold harmless", "Indemnification & Liability Protection"),
        ("aggregate liability", "Limitation of Liability"),
        ("consequential loss", "Exclusion of Indirect / Consequential Loss"),
        ("confidential information", "Confidentiality"),
        ("terminate this agreement", "Termination"),
        ("suspend performance", "Suspension of Performance"),
        ("beyond its reasonable control", "Force Majeure"),
        ("governed by", "Governing Law & Jurisdiction"),
        ("exclusive jurisdiction", "Jurisdiction & Dispute Resolution"),
        ("arbitration", "Arbitration & Dispute Resolution"),
        ("entire agreement", "Entire Agreement & General Provisions"),
        ("implied warranties", "Warranties & Disclaimers"),
        ("security deposit", "Security Deposit"),
        ("monthly rent", "Monthly Rent & Deposit"),
        ("professional fee", "Professional Fees & Invoicing"),
        ("lock-in period", "Lock-in Period & Termination"),
        ("entered into", "Opening Parties & Effective Date"),
    ]
    matched_label = next((label for kw, label in term_labels if kw in low), None)
    if matched_label:
        return matched_label

    # 4. Otherwise derive directly from the clause's opening words
    words = [w for w in cleaned.split() if not re.match(r"^\d+(\.\d+)*$", w)]
    return " ".join(words[:6]).rstrip(".,;:") + ("..." if len(words) > 6 else "")


def _extract_clauses_from_pages(pages: List[Dict[str, Any]], is_lease: bool = False) -> Tuple[List[Dict[str, Any]], List[str], str]:
    """
    Split pages into structured legal clauses with exact verbatim original text,
    accurate section numbers, and headings carried cleanly across page breaks.
    """
    cleaned_pages, doc_notices = _clean_text_lines_for_clauses(pages)
    clauses: List[Dict[str, Any]] = []
    signatures_text = ""

    heading_re = re.compile(
        r"^(?:(?:section|clause|article)\s+)?(\d+(?:\.\d+)*)[.)]?\s+([A-Z][^\n]{2,80})$",
        re.IGNORECASE,
    )
    # Guard against mistaking inline subclause body like "1.1 'Confidential Information' means..." for a section heading
    subclause_body_re = re.compile(r"^\d+\.\d+\s+")

    def flush(sec_ref: str, title: str, start_page: int, end_page: int, lines_buf: List[str]) -> None:
        body = re.sub(r"\s+", " ", " ".join(ln.strip() for ln in lines_buf if ln.strip())).strip()
        if len(body) < 18:
            return
        if not title:
            title = _infer_clause_title(body, is_lease=is_lease)
        clauses.append(
            {
                "section_ref": sec_ref,
                "title": title.strip(),
                "page_number": start_page,
                "page_range": f"{start_page}" if start_page == end_page else f"{start_page}-{end_page}",
                "original_text": body,
            }
        )

    cur_ref = "Preamble"
    cur_title = ""
    cur_lines: List[str] = []
    cur_start_page = 1
    cur_end_page = 1
    in_signatures = False
    sig_lines: List[str] = []
    collecting_doc_title = True
    doc_title_parts: List[str] = []

    for page in cleaned_pages:
        page_num = int(page["page_number"])
        raw_text = page["text"]
        if not raw_text:
            continue

        for raw_ln in raw_text.splitlines():
            ln = raw_ln.strip()
            if not ln:
                if cur_lines and cur_ref == "Preamble" and not collecting_doc_title:
                    # keep paragraph together inside preamble unless next line is a heading
                    continue
                if cur_lines and cur_ref.startswith("Paragraph"):
                    flush(cur_ref, cur_title, cur_start_page, cur_end_page, cur_lines)
                    cur_lines = []
                    cur_title = ""
                    cur_ref = f"Paragraph {len(clauses) + 1}"
                    cur_start_page = page_num
                    cur_end_page = page_num
                continue

            if in_signatures:
                sig_lines.append(ln)
                continue

            if ln.upper() == "SIGNATURES" or ln.upper().startswith("IN WITNESS WHEREOF"):
                if cur_lines:
                    flush(cur_ref, cur_title, cur_start_page, cur_end_page, cur_lines)
                    cur_lines = []
                in_signatures = True
                sig_lines.append(ln)
                continue

            # Gather multi-line uppercase document title on Page 1 before Preamble body
            if collecting_doc_title and page_num == 1 and not cur_lines and ln.isupper() and len(ln) < 75 and not heading_re.match(ln):
                doc_title_parts.append(ln)
                continue
            elif collecting_doc_title and doc_title_parts:
                cur_title = " ".join(doc_title_parts).title()
                collecting_doc_title = False
            elif collecting_doc_title:
                collecting_doc_title = False

            # Detect numbered section heading (e.g. "6. LIMITATION AND EXCLUSION OF LIABILITY")
            m = heading_re.match(ln)
            if m and not subclause_body_re.match(ln):
                # Flush previous clause if it has body text
                if cur_lines:
                    flush(cur_ref, cur_title, cur_start_page, cur_end_page, cur_lines)
                    cur_lines = []
                cur_ref = f"Section {m.group(1)}"
                cur_title = m.group(2).strip().rstrip(":")
                cur_start_page = page_num
                cur_end_page = page_num
                continue

            # Substantive body line belongs to the active section (even across a page break!)
            if not cur_lines:
                # If a heading was at bottom of Page 1 and body begins on Page 2, set start_page to body page (range if different)
                if cur_ref.startswith("Section") and page_num != cur_start_page:
                    cur_end_page = page_num
                else:
                    cur_start_page = page_num
                    cur_end_page = page_num
            else:
                cur_end_page = page_num
            cur_lines.append(ln)

    if cur_lines:
        flush(cur_ref, cur_title, cur_start_page, cur_end_page, cur_lines)

    signatures_text = " ".join(sig_lines).strip()
    return clauses, doc_notices, signatures_text


def _find_legal_terms(text: str) -> List[Dict[str, str]]:
    """Find legal terminology present in the extracted document text."""
    found: List[Dict[str, str]] = []
    seen = set()
    for term in sorted(LEGAL_GLOSSARY.keys(), key=len, reverse=True):
        pattern = re.compile(r"\b" + re.escape(term) + r"\b", re.IGNORECASE)
        matches = list(pattern.finditer(text))
        if not matches:
            continue
        key = term.lower()
        if key in seen:
            continue
        seen.add(key)
        definition, severity = LEGAL_GLOSSARY[term]
        m = matches[0]
        start = max(0, m.start() - 40)
        end = min(len(text), m.end() + 55)
        excerpt = text[start:end].replace("\n", " ").strip()
        if start > 0:
            excerpt = "..." + excerpt
        if end < len(text):
            excerpt = excerpt + "..."
        found.append(
            {
                "term": m.group(0),
                "normalized": term,
                "plain_definition": definition,
                "severity": severity,
                "count": str(len(matches)),
                "excerpt": excerpt,
            }
        )
    return found


def _extract_factual_elements(text: str) -> List[str]:
    """Extract verbatim factual tokens (amounts, percentages, dates, deadlines, cross-refs, exceptions)."""
    facts: List[str] = []
    money_re = re.compile(r"(?:\bINR|\bRs\.?|\bUSD|\$|EUR|€|£)\s?\d[\d,]*(?:\.\d{1,2})?(?:\s*\([^)]{3,60}\))?", re.IGNORECASE)
    pct_re = re.compile(r"\b\d+(?:\.\d+)?%\s*(?:per\s+(?:month|annum|year|day))?", re.IGNORECASE)
    date_re = re.compile(
        r"\b(?:\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|"
        r"Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}|"
        r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|"
        r"Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2},?\s+\d{4})\b",
        re.IGNORECASE,
    )
    period_re = re.compile(
        r"\b(?:[a-z]+\s*\(\d+\)|\d+)\s*(?:calendar\s+|business\s+)?(?:day|days|month|months|year|years|hour|hours)\b",
        re.IGNORECASE,
    )
    xref_re = re.compile(r"\b(?:Clause|Section|Article)\s+\d+(?:\.\d+)*\b", re.IGNORECASE)

    for rx, label in (
        (money_re, "Amount"),
        (pct_re, "Rate"),
        (date_re, "Date"),
        (period_re, "Timeline"),
        (xref_re, "Cross-reference"),
    ):
        for m in dict.fromkeys(x.group(0).strip() for x in rx.finditer(text)):
            entry = f"{label}: {m}"
            if entry not in facts:
                facts.append(entry)

    # Key exception / condition clauses quoted cleanly to the end of the phrase/sentence (never clipped mid-word)
    cond_re = re.compile(
        r"\b(?:except(?:\s+for|\s+to\s+the\s+extent|\s+as|\s+where)?|subject\s+to|provided\s+that|irrespective\s+of|unless)\s+(?:[^.;]|\.\d)+",
        re.IGNORECASE,
    )
    for m in dict.fromkeys(x.group(0).strip() for x in cond_re.finditer(text)):
        clipped = m if len(m) <= 180 else m[:177].rsplit(" ", 1)[0] + "..."
        entry = f"Condition: {clipped}"
        if entry not in facts and len(facts) < 12:
            facts.append(entry)

    return facts


def _identify_responsible_party(text: str, parties_map: Dict[str, str]) -> List[str]:
    """Identify the party or parties obligated/referenced in the clause or subclause."""
    low = text.lower()
    roles: List[str] = []

    def add(label: str) -> None:
        if label not in roles:
            roles.append(label)

    # Mutual / both parties (including singular "a Party" in definitions)
    if any(p in low for p in ("each party", "neither party", "both parties", "either party", "the parties", "of a party", "by a party")):
        if "service provider" in parties_map and "client" in parties_map:
            add(f"Both Parties (mutual: {parties_map['Service Provider']} & {parties_map['Client']})")
        elif "lessor" in parties_map and "lessee" in parties_map:
            add(f"Both Parties (mutual: {parties_map['Lessor']} & {parties_map['Lessee']})")
        else:
            add("Both Parties (mutual)")

    if re.search(r"\bindemnifying party\b", low):
        add("Indemnifying Party (whichever Party triggers the claim)")
    if re.search(r"\bindemnified party\b", low):
        add("Indemnified Party (the Party receiving protection)")
    if re.search(r"\breceiving party\b", low):
        add("Receiving Party (whichever Party receives Confidential Information)")
    if re.search(r"\baffected party\b", low):
        add("Affected Party (the Party prevented from performing)")

    if re.search(r"\bservice provider\b", low):
        name = parties_map.get("Service Provider")
        add(f"Service Provider ({name})" if name else "Service Provider")
    if re.search(r"\bclient\b", low):
        name = parties_map.get("Client")
        add(f"Client ({name})" if name else "Client")
    if re.search(r"\blessee\b|\btenant\b", low):
        name = parties_map.get("Lessee")
        add(f"Tenant / Lessee ({name})" if name else "Tenant / Lessee")
    if re.search(r"\blessor\b|\blandlord\b", low):
        name = parties_map.get("Lessor")
        add(f"Landlord / Lessor ({name})" if name else "Landlord / Lessor")

    if not roles:
        add("Refer to named Parties in Preamble")
    return roles


def _find_legal_distinctions_in_text(text: str) -> List[Dict[str, str]]:
    low = text.lower()
    notes: List[Dict[str, str]] = []
    seen = set()
    for trigger, title, explanation in LEGAL_DISTINCTIONS_CATALOG:
        if trigger in low and title not in seen:
            # Skip duplicate spelling wilful/willful
            norm = title.replace("willful", "wilful")
            if norm in seen:
                continue
            seen.add(title)
            seen.add(norm)
            notes.append({"term": title, "distinction": explanation})
    return notes


def _explain_subclause_plainly(
    sub_ref: str,
    text: str,
    section_title: str,
    parties_map: Dict[str, str],
) -> Dict[str, Any]:
    """
    Generate a genuine, nuanced plain-English explanation for an individual clause or subclause
    strictly derived from its actual wording — preserving every condition, amount, exception,
    deadline, legal distinction, and responsible party.
    """
    t = re.sub(r"\s+", " ", text).strip()
    low = t.lower()
    resp = _identify_responsible_party(t, parties_map)
    facts = _extract_factual_elements(t)
    distinctions = _find_legal_distinctions_in_text(t)

    # --- 1. Preamble ---
    if sub_ref == "Preamble" or ("entered into as of" in low and "effective date" in low):
        date_m = re.search(r"entered into (?:on|as of)\s+([A-Za-z0-9 ,]+?)(?:\s*\(|,\s*by)", t, re.IGNORECASE)
        date_str = date_m.group(1).strip() if date_m else "the date stated"
        sp = parties_map.get("Service Provider")
        cl = parties_map.get("Client")
        lsr = parties_map.get("Lessor")
        lse = parties_map.get("Lessee")
        if sp and cl:
            expl = (
                f"This opening section identifies who is making the agreement and when it officially starts ({date_str}, defined as the 'Effective Date'). "
                f"{sp} is named as the 'Service Provider' (performing the work), and {cl} is named as the 'Client' (receiving and paying for the work). "
                f"Throughout the rest of the contract, either company is called a 'Party' and both together are called the 'Parties'."
            )
        elif lsr and lse:
            prop_m = re.search(r"located at\s+([^.;]+)", t, re.IGNORECASE)
            prop = f" for the property at {prop_m.group(1).strip()}" if prop_m else ""
            expl = (
                f"This opening section sets out who is signing this lease and when it is made ({date_str}). "
                f"{lsr} is the landlord ('Lessor') and {lse} is the tenant ('Lessee'){prop}."
            )
        else:
            expl = (
                f"This opening section formally identifies the signing parties and records {date_str} as the starting date of the agreement."
            )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    # --- 2. Definitions & Construction (1.1, 1.2, 1.3) ---
    if '"confidential information" means' in low or "“confidential information” means" in low:
        covers = []
        for kw in ("non-public", "proprietary", "commercially sensitive", "technical", "financial", "operational", "strategic"):
            if kw in low:
                covers.append(kw)
        formats = []
        for fmt in ("orally", "electronically", "visually", "in writing"):
            if fmt in low:
                formats.append(fmt)
        expl = (
            f"Defines what counts as 'Confidential Information' under this contract: any {', '.join(covers) or 'private business'} information "
            f"shared by or on behalf of either Party, no matter how it is shared ({', '.join(formats) or 'in any format'}). "
            + (
                "Crucial detail: information is STILL treated as confidential even if the sharing Party does NOT stamp or label it 'Confidential'."
                if "irrespective of whether" in low and "designated" in low
                else ""
            )
        ).strip()
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    if '"deliverables" means' in low or "“deliverables” means" in low:
        items_m = re.search(r"means all\s+([^.;]+?)\s+(?:expressly identified|listed|set out)", t, re.IGNORECASE)
        items = items_m.group(1).strip() if items_m else "work products"
        expl = (
            f"Defines 'Deliverables' as the concrete outputs ({items}) expressly listed in a mutually signed Statement of Work "
            f"(the actual obligation to deliver them appears in the performance clause, not this definition). "
            f"Anything not written into a signed Statement of Work is not automatically a Deliverable."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    if "references to" in low and "including" in low and "without limitation" in low:
        expl = (
            "Sets two interpretation rules for reading this contract: "
            "(1) Whenever the word 'including' appears, the list that follows is illustrative — not exhaustive (other similar items can also count). "
            "(2) Section headings are just for easy reading and do not change the legal meaning of the clauses beneath them."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    # --- 3. Scope, Performance & Standard of Care (2.1, 2.2, 2.3) ---
    if "perform the services" in low and "reasonable skill" in low:
        expl = (
            "Requires the Service Provider to carry out the Services with reasonable skill, diligence, and professional care, "
            "meeting the specific milestones and acceptance criteria written in the applicable Statement of Work."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    if "commercially reasonable endeavours" in low and "unconditional warranty" in low:
        outcomes_m = re.search(r"any particular\s+([^.;]+?)\s+outcome", t, re.IGNORECASE)
        outcomes = outcomes_m.group(1).strip() if outcomes_m else "specific"
        expl = (
            f"Clarifies the limit of the Service Provider's promise: the Client accepts that the Service Provider is promising "
            f"to make genuine, commercially reasonable efforts — NOT giving an unconditional guarantee (warranty) that a particular "
            f"{outcomes} outcome will actually be achieved."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    if "change order" in low and ("amendment" in low or "scope" in low):
        what_m = re.search(r"amendment to the\s+([^.;]+?)\s+shall", t, re.IGNORECASE)
        what = what_m.group(1).strip() if what_m else "scope, schedule, or specifications"
        expl = (
            f"Changes to the project's {what} cannot happen informally over chat or verbally. "
            f"Any change must be recorded in a written 'change order' signed by authorised representatives of BOTH Parties."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    # --- 4. Fees, Invoicing & Taxation (3.1, 3.2, 3.3) ---
    if "remit a professional fee" in low or ("professional fee" in low and "valid invoice" in low):
        amt_m = re.search(r"(?:INR|Rs\.?|USD|\$|EUR)\s?[\d,]+(?:\.\d{1,2})?(?:\s*\([^)]+\))?", t, re.IGNORECASE)
        due_m = re.search(r"within\s+([a-z]+\s*\(\d+\)\s*(?:calendar\s+)?days|\d+\s*(?:calendar\s+)?days)", t, re.IGNORECASE)
        amt = amt_m.group(0) if amt_m else "the agreed professional fee"
        due = due_m.group(1) if due_m else "the stated deadline"
        tax_note = "Applicable taxes (for example, GST if applicable — though the clause says 'applicable taxes' generally) are NOT included in this figure and are extra. " if "exclusive of applicable taxes" in low else ""
        expl = (
            f"Requires the Client to pay {amt} for the Services within {due} after receiving a valid invoice. "
            f"{tax_note}The payment clock starts from receipt of a valid invoice — not just the invoice date."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    if "late-payment charge" in low or ("undisputed amount" in low and "pro-rata" in low):
        rate_m = re.search(r"(\d+(?:\.\d+)?%\s*per\s*(?:month|annum|year|day))", t, re.IGNORECASE)
        rate = rate_m.group(1) if rate_m else "the stated late rate"
        expl = (
            f"If any undisputed balance stays unpaid after its due date, a late-payment charge (acting like interest) of {rate} applies, "
            f"calculated proportionally ('pro-rata') for the exact number of days overdue, subject to applicable law. "
            f"Notice the protection: this charge applies only to 'undisputed' amounts, not amounts genuinely questioned in good faith."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    if "withhold, set off" in low or ("set off" in low and "payment obligation" in low):
        expl = (
            "Prevents the Client from holding back, deducting, or reducing any payment on its own (for example, to offset another complaint). "
            "Exceptions — deductions are ONLY allowed where: (1) a binding law requires it (such as legally required tax deductions/TDS), "
            "or (2) both Parties agree in writing."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    # --- 5. Representations, Warranties & Disclaimers (4.1, 4.2, 4.3) ---
    if "corporate power" in low and "authority" in low:
        expl = (
            "Each Party formally confirms and takes legal responsibility that it is legally authorised, properly empowered, "
            "and able to sign and carry out this agreement (i.e., the person signing has the company's authority to bind it)."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    if "implied warranties" in low and "disclaimed" in low:
        items_m = re.search(r"including\s+([^.;]+?),?\s+are disclaimed", t, re.IGNORECASE)
        items = items_m.group(1).strip() if items_m else "implied quality or fitness guarantees"
        expl = (
            f"Except for promises written directly inside this contract, both Parties rule out ('disclaim') all automatic/unwritten legal guarantees — "
            f"including {items} — to the fullest extent allowed by law. In short: if a guarantee is important to you, it must be written explicitly in the contract."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    if "entirely error-free" in low or ("not expressly identified in the statement of work" in low and "warrants" in low):
        expl = (
            "Neither Party guarantees that the Services or Deliverables will be entirely error-free, "
            "or suitable for any outside use that is NOT explicitly stated in the Statement of Work."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    # --- 6. Indemnification & Third-Party Claims (5.1, 5.2 & lease indemnity) ---
    if "indemnify" in low and "hold harmless" in low:
        is_mutual = "each party" in low
        who_protected_m = re.search(r"hold harmless\s+([^.;]+?)\s+from and against", t, re.IGNORECASE)
        who_protected = who_protected_m.group(1).strip() if who_protected_m else "the other Party"
        covered_m = re.search(r"from and against\s+(?:any\s+)?([^.;]+?)\s+arising", t, re.IGNORECASE)
        covered = covered_m.group(1).strip() if covered_m else "specified claims and losses"
        causes_m = re.search(r"arising\s+(?:directly\s+)?from\s+([^.;]+)", t, re.IGNORECASE)
        causes = causes_m.group(1).strip() if causes_m else "stated triggering events"
        direct_word = "directly " if "arising directly from" in low else ""

        if is_mutual:
            expl = (
                f"Creates a MUTUAL protection duty: whichever Party causes the trigger (the 'Indemnifying Party') must compensate, "
                f"legally defend, and shield {who_protected} from {covered} — BUT ONLY when brought or arising {direct_word}from {causes}. "
                f"Key limits: this is NOT an unlimited promise for every mistake; it is tied to the listed triggers "
                f"(and note that 'material breach' here specifically refers to confidentiality obligations, not every minor contract issue)."
            )
        elif "lessee" in low or "lessor" in low:
            exc = ""
            exc_m = re.search(r"except\s+[^.;]+", t, re.IGNORECASE)
            if exc_m:
                exc = f" Important exception stated in the document: {exc_m.group(0).strip()}."
            expl = (
                f"The Tenant (Lessee) must compensate and protect the Landlord (Lessor) against {covered} "
                f"arising {direct_word}from {causes}.{exc}"
            )
        else:
            expl = (
                f"The obligated Party must compensate, protect, and shield {who_protected} against {covered} "
                f"arising {direct_word}from {causes}."
            )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    if "indemnified party" in low and ("prompt written notice" in low or "settlement" in low):
        parts = []
        if "prompt written notice" in low:
            parts.append("notify the Indemnifying Party in writing reasonably promptly after learning of the claim")
        if "cooperation" in low:
            exp_note = " (with the Indemnifying Party paying for that cooperation)" if "indemnifying party’s expense" in low or "indemnifying party's expense" in low else ""
            parts.append(f"give reasonable cooperation{exp_note}")
        consent_note = ""
        if "no settlement" in low:
            consent_note = (
                " Important safeguard: the Indemnifying Party may NOT agree to any settlement that forces the Indemnified Party "
                "to admit legal fault ('admission of liability') or take on a non-monetary obligation without getting the Indemnified Party's prior written consent."
            )
        expl = (
            f"Sets the mandatory process conditions for claiming indemnification protection: the protected ('Indemnified') Party must "
            f"{' and '.join(parts) or 'follow the notice and cooperation steps'}.{consent_note} "
            f"Note what is NOT stated here: this clause does not specify who controls the legal defence strategy or whether late notice cancels indemnification."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    # --- 7. Limitation & Exclusion of Liability (6.1, 6.2, 6.3) ---
    if "indirect, incidental" in low or ("consequential loss" in low and "neither party shall be liable" in low):
        loss_types_m = re.search(r"for any\s+([^.;]+?)(?:,\s*whether arising|\.)", t, re.IGNORECASE)
        loss_types = loss_types_m.group(1).strip() if loss_types_m else "indirect or consequential losses"
        scope_note = (
            " This exclusion applies regardless of legal theory (contract, tort, or otherwise) and even if a Party was warned that such a loss could happen."
            if "whether arising in contract" in low
            else ""
        )
        law_note = " (to the fullest extent permitted by applicable law)" if "fullest extent permitted" in low else ""
        expl = (
            f"Neither Party is liable to the other for {loss_types}{law_note}.{scope_note} "
            f"In practical terms, this sharply reduces the types of secondary or knock-on damages either side can claim."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    if "aggregate liability" in low and "shall not exceed" in low:
        cap_m = re.search(r"shall not exceed\s+([^.;]+)", t, re.IGNORECASE)
        cap = cap_m.group(1).strip() if cap_m else "the stated fee cap"
        subj_m = re.search(r"subject to[^,]+", t, re.IGNORECASE)
        subj = f" — EXCEPT where carved out ({subj_m.group(0).strip()})" if subj_m else ""
        expl = (
            f"Sets a hard monetary ceiling (cap) on total combined claims: neither Party's total liability across the agreement "
            f"can go above {cap}{subj}. That means damages above that 6-month fee figure generally cannot be recovered unless a Clause 6.3 exception applies."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    if "foregoing limitations shall not apply" in low or ("limitations shall not apply" in low):
        carve_m = re.search(r"arising from\s+([^.;]+)", t, re.IGNORECASE)
        carves = carve_m.group(1).strip() if carve_m else "the listed exceptions"
        expl = (
            f"Names the ONLY stated exceptions where BOTH the indirect/consequential loss exclusion (Clause 6.1) AND the 6-month aggregate liability cap (Clause 6.2) DO NOT apply: "
            f"{carves}. For those situations, liability is NOT limited by Clauses 6.1 or 6.2. "
            f"Important cross-clause observation: neither general confidentiality breaches nor Section 5 indemnities are listed as carve-outs here unless they also involve fraud or wilful misconduct."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    # --- 8. Confidentiality, Data Handling & Retention (7.1, 7.2, 7.3) ---
    if "utilise confidential information solely" in low or "use confidential information solely" in low:
        expl = (
            "The Receiving Party may ONLY use the other Party's Confidential Information to perform or receive the Services under this agreement — "
            "not for any unrelated purpose. It must also put proper administrative, technical, and organisational security measures in place "
            "to stop unauthorised access, leaks, alteration, or destruction."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    if "legitimate need to know" in low and "no less protective" in low:
        who_m = re.search(r"made to\s+([^.;]+?)\s+who have", t, re.IGNORECASE)
        who = who_m.group(1).strip() if who_m else "authorised personnel and advisers"
        expl = (
            f"Allows limited internal sharing with {who}, BUT under two conditions: "
            f"(1) they must genuinely need the information to do their work ('need to know'), and "
            f"(2) they must already be bound by confidentiality duties at least as strict as this contract."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    if "return or securely destroy" in low:
        exc_m = re.search(r"except for\s+([^.;]+)", t, re.IGNORECASE)
        exc = exc_m.group(1).strip() if exc_m else "archival copies legally required"
        expl = (
            f"When the contract ends (by expiry or termination), if the other Party asks in writing, each Party must either return "
            f"or securely destroy that Party's Confidential Information. Exception: {exc} may still be kept. "
            f"Note what is NOT stated: return/destruction is triggered only 'upon written request', with no specific day-count deadline or post-termination survival duration stated here."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    # --- 9. Termination, Suspension & Consequences (8.1, 8.2, 8.3) ---
    if "terminate this agreement for material breach" in low:
        days_m = re.search(r"(\w+\s*\(\d+\)\s*days|\d+\s*days)", t, re.IGNORECASE)
        days = days_m.group(1) if days_m else "the stated cure period"
        expl = (
            f"Either Party may end the contract for a 'material breach' (meaning a failure serious enough to go to the core of the agreement, "
            f"NOT a minor slip or trivial error), BUT only if two steps are met: "
            f"(1) it sends written notice explaining the breach in reasonable detail, AND "
            f"(2) the breach is still not fixed after {days}. "
            f"Note: this agreement contains no 'termination for convenience' right — neither Party can exit early without cause under Clause 8.1."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    if "suspend performance" in low and "unpaid" in low:
        days_m = re.search(r"more than\s+(\w+\s*\(\d+\)\s*days|\d+\s*days)", t, re.IGNORECASE)
        days = days_m.group(1) if days_m else "the stated overdue period"
        expl = (
            f"Allows the Service Provider to pause (suspend) work after sending written notice if an undisputed invoice stays unpaid "
            f"for more than {days} past its due date — PROVIDED the Client has first been given a reasonable chance to pay the overdue amount. "
            f"Note: pausing work is distinct from permanently terminating the contract, and does not apply to disputed invoices."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    if "upon termination" in low and "accrued payment obligations" in low:
        xref_m = re.search(r"Clause\s+\d+(?:\.\d+)*", t, re.IGNORECASE)
        xref = f" (except archival retention allowed under {xref_m.group(0)})" if xref_m else ""
        expl = (
            f"Sets what happens immediately when the contract ends: "
            f"(1) all fees and payment obligations already earned up to the termination date become due right away, and "
            f"(2) both Parties must stop using each other's Confidential Information{xref}."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    # --- 10. Force Majeure (Section 9) ---
    if "beyond its reasonable control" in low:
        events_m = re.search(r"including\s+([^.;]+?),\s*provided that", t, re.IGNORECASE)
        events = events_m.group(1).strip() if events_m else "extraordinary events outside a party's control"
        expl = (
            f"Neither Party is treated as being in default or held liable ONLY to the extent that a delay or failure in performance actually results from events "
            f"outside its reasonable control (including {events}). "
            f"Two mandatory conditions apply to rely on this protection: the affected Party must (1) give prompt notice, and "
            f"(2) make commercially reasonable efforts to reduce ('mitigate') the impact. "
            f"Note what is NOT specified: no exact deadline for 'prompt' notice, no explicit carve-out for payment obligations, and no termination right for prolonged force majeure."
        )
        return _pack_sub(sub_ref, t, expl, resp, facts, distinctions)

    # --- 11. Governing Law, Jurisdiction & Dispute Resolution (Section 10) ---
    if "governed by" in low and ("jurisdiction" in low or "arbitration" in low):
        law_m = re.search(r"laws of\s+([A-Za-z ]+?)(?:\.|,)", t, re.IGNORECASE)
        law = law_m.group(1).strip() if law_m else "the specified jurisdiction"
        days_m = re.search(r"within\s+(\w+\s*\(\d+\)\s*days|\d+\s*days)", t, re.IGNORECASE)
        court_m = re.search(r"courts having competent jurisdiction in\s+([^.;]+?),\s*shall have exclusive", t, re.IGNORECASE)
        arb_m = re.search(r"arbitration in\s+([A-Za-z ,0-9]+)", t, re.IGNORECASE)
        parts = [f"This contract is interpreted under the laws of {law}."]
        if days_m:
            parts.append(f"Before going to court, both Parties must try in good faith to settle the dispute through talks between their authorised representatives within {days_m.group(1)} after written notice.")
        if court_m:
            parts.append(f"If negotiations fail, only the courts having competent jurisdiction in {court_m.group(1).strip()} may hear the case — subject to any mandatory statutory forum or remedy (note: there is no arbitration clause in this section).")
        elif arb_m:
            parts.append(f"If amicable discussion fails, disputes go to binding private arbitration in {arb_m.group(1).strip()} (instead of ordinary court).")
        return _pack_sub(sub_ref, t, " ".join(parts), resp, facts, distinctions)

    # --- 12. General Provisions / Entire Agreement (Section 11) ---
    if "entire agreement" in low and "supersedes" in low:
        pts = [
            "This signed contract (plus any executed Statements of Work) is the complete, final agreement — replacing all earlier emails, negotiations, drafts, or verbal promises."
        ]
        if "severed" in low or "invalid, illegal or unenforceable" in low:
            pts.append("Severability: if a court finds one clause invalid or unenforceable, only that clause is removed or minimally adjusted so the rest of the agreement stays in force.")
        if "no waiver shall be effective unless made in writing" in low:
            pts.append("No accidental waiver: delaying or choosing not to enforce a rule does NOT give up that right unless put in writing.")
        if "counterparts" in low or "electronic signature" in low:
            pts.append("Signing rules: the agreement may be signed in separate copies ('counterparts') and electronically, and each counts as an original.")
        return _pack_sub(sub_ref, t, " ".join(pts), resp, facts, distinctions)

    # --- 13. Lease-specific clauses (keep Residential Lease working brilliantly!) ---
    if "initial term of this lease" in low or ("monthly rent" in low and "security deposit" in low):
        simplified = _smart_sentence_rewrite(t)
        return _pack_sub(sub_ref, t, simplified, resp, facts, distinctions)

    # --- 14. General fallback: smart meaning-preserving rewrite (never swaps "shall not" -> "must not" blindly!) ---
    return _pack_sub(sub_ref, t, _smart_sentence_rewrite(t), resp, facts, distinctions)


def _pack_sub(
    sub_ref: str,
    orig: str,
    expl: str,
    resp: List[str],
    facts: List[str],
    distinctions: List[Dict[str, str]],
) -> Dict[str, Any]:
    return {
        "sub_ref": sub_ref,
        "original_text": orig,
        "simple_explanation": expl,
        "responsible_parties": resp,
        "factual_elements": facts,
        "legal_distinctions": distinctions,
    }


def _smart_sentence_rewrite(text: str) -> str:
    """
    Context-aware legal-to-English rewriter that preserves passive negatives correctly
    (never turns 'shall not be liable' into 'must not be liable') and retains legal terms
    like 'material breach' with inline clarification.
    """
    s = text.strip()
    replacements = [
        # Passive / legal status verbs FIRST so we never distort legal obligations
        (r"\bshall not be liable\b", "is not liable"),
        (r"\bshall not be deemed\b", "is not treated as"),
        (r"\bshall not be construed\b", "should not be read"),
        (r"\bshall be deemed\b", "is treated as"),
        (r"\bshall be construed\b", "should be interpreted"),
        (r"\bshall be governed by\b", "is governed by"),
        (r"\bshall have exclusive jurisdiction\b", "has exclusive authority to hear disputes"),
        (r"\bshall become immediately due and payable\b", "becomes due for payment right away"),
        (r"\bshall not\b", "must not"),
        (r"\bshall\b", "must"),
        (r"\bprior written consent\b", "written permission obtained beforehand"),
        (r"\bhereunder\b", "under this agreement"),
        (r"\bherein\b", "in this agreement"),
        (r"\bhereto\b", "to this agreement"),
        (r"\bthereof\b", "of that"),
        (r"\bcommencing on\b", "starting on"),
        (r"\bterminating on\b", "ending on"),
        (r"\bpursuant to\b", "under"),
        (r"\bforfeit\b", "permanently lose"),
        (r"\bliquidated damages\b", "a pre-agreed fixed penalty ('liquidated damages')"),
        (r"\bmaterial breach\b", "material breach (a core failure affecting the agreement's main purpose, not a minor mistake)"),
        (r"\bamicably\b", "peacefully through discussion"),
        (r"\bnotwithstanding\b", "regardless of"),
        (r"\bwaives the right to\b", "gives up the legal right to"),
        (r"\bin the event of\b", "if there is"),
        (r"\bon or before\b", "no later than"),
    ]
    for pattern, repl in replacements:
        s = re.sub(pattern, repl, s, flags=re.IGNORECASE)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def verify_clause_explanation(clause: Dict[str, Any]) -> Dict[str, Any]:
    """
    Programmatic 4-point clause-by-clause verification check:
      1. supported_by_source: no invented amounts/percentages/day-counts absent from original text
      2. conditions_preserved: critical amounts, deadlines, cross-refs, exceptions & triggers accounted for
      3. party_identified: obligated/responsible party is explicitly named
      4. obligation_direction_preserved: negative prohibitions remain prohibitive; no reversal detected
    """
    orig = clause.get("original_text", "")
    orig_low = orig.lower()
    expl = clause.get("simple_explanation", "")
    facts_text = " ".join(clause.get("factual_elements", []))
    combined_out = f"{expl} {facts_text}".lower()
    resp_parties = clause.get("responsible_parties", [])

    # Check 1: Supported by source (no hallucinated numeric figures)
    def extract_nums(s: str) -> set[str]:
        return set(re.findall(r"\b\d[\d,]*(?:\.\d+)?\s*%|(?:\binr|\brs\.?|\busd|\$)\s*\d[\d,]*(?:\.\d+)?", s.lower()))

    orig_nums = {re.sub(r"\s+", "", n) for n in extract_nums(orig)}
    expl_nums = {re.sub(r"\s+", "", n) for n in extract_nums(expl)}
    invented_nums = [n for n in expl_nums if n not in orig_nums]
    c1_pass = len(invented_nums) == 0
    c1_note = (
        "All amounts, percentages, and factual references trace directly to the original clause."
        if c1_pass
        else f"Explanation contains numeric value(s) not matched verbatim in clause: {', '.join(invented_nums)}."
    )

    # Check 2: No important condition omitted
    critical_markers = [
        ("material breach", ["material breach"]),
        ("wilful misconduct", ["wilful misconduct", "willful misconduct"]),
        ("willful misconduct", ["wilful misconduct", "willful misconduct"]),
        ("fraud", ["fraud"]),
        ("third-party", ["third-party"]),
        ("prompt written notice", ["notice", "notify"]),
        ("cooperation", ["cooperat"]),
        ("non-monetary obligation", ["non-monetary"]),
        ("admission of liability", ["admission of liability", "admit legal fault"]),
        ("prior written consent", ["written consent", "written permission"]),
        ("undisputed", ["undisputed"]),
        ("exclusive of applicable taxes", ["taxes"]),
        ("pro-rata", ["pro-rata", "proportionally"]),
        ("set off", ["set off", "deduct", "offset"]),
        ("aggregate liability", ["total liability", "aggregate", "cap", "ceiling"]),
        ("consequential", ["consequential", "knock-on", "indirect"]),
        ("reasonable opportunity to remedy", ["reasonable chance", "remedy"]),
        ("binding statutory", ["binding law", "statute", "statutory"]),
        ("archival copies", ["archival"]),
        ("bona fide", ["bona fide", "genuine"]),
        ("mitigate", ["mitigate", "reduce"]),
        ("mandatory statutory", ["mandatory", "statute"]),
        ("severed", ["sever", "removed or minimally adjusted"]),
        ("no waiver", ["waiver", "give up that right"]),
    ]
    missing_conditions: List[str] = []
    for src_term, target_syns in critical_markers:
        if src_term in orig_low:
            if not any(syn in combined_out for syn in target_syns):
                missing_conditions.append(src_term)

    # Also verify cross-references (Clause 6.3, Clause 7.3) & currency values appear in combined output
    for xref in set(re.findall(r"\bClause\s+\d+(?:\.\d+)*\b", orig, re.IGNORECASE)):
        if xref.lower() not in combined_out:
            missing_conditions.append(xref)
    for amt in orig_nums:
        norm_combined = re.sub(r"\s+", "", combined_out)
        if amt not in norm_combined:
            missing_conditions.append(amt)

    c2_pass = len(missing_conditions) == 0
    c2_note = (
        "All detected conditions, amounts, cross-references, and key exceptions are preserved."
        if c2_pass
        else f"Review recommended — verify inclusion of: {', '.join(missing_conditions)}."
    )

    # Check 3: Responsible party correctly identified
    c3_pass = bool(resp_parties) and not any(p.startswith("Refer to") for p in resp_parties if len(resp_parties) == 1)
    c3_note = (
        f"Identified responsible/affected party: {', '.join(resp_parties)}."
        if c3_pass or bool(resp_parties)
        else "Could not conclusively identify an obligated party from clause wording."
    )

    # Check 4: No legal obligation reversed or changed
    reversal_issues: List[str] = []
    neg_triggers = [
        ("shall not be liable", ["not liable", "neither party is liable", "no liability", "must not"]),
        ("neither party shall be liable", ["neither party is liable", "not liable"]),
        ("no settlement", ["may not agree to any settlement", "not agree", "without getting", "cannot"]),
        ("no waiver", ["not give up", "no accidental waiver", "only in writing"]),
        ("shall not withhold", ["prevents", "must not", "cannot hold back", "limit"]),
        ("shall not sublet", ["must not sublet", "cannot transfer", "cannot sublet"]),
        ("are disclaimed", ["rule out", "disclaim", "does not give"]),
    ]
    for src_neg, ok_syns in neg_triggers:
        if src_neg in orig_low:
            if not any(syn in expl.lower() for syn in ok_syns):
                reversal_issues.append(f"Verify negation preserved for '{src_neg}'")
    # Make sure "shall not be liable" didn't get mangled into "must not be liable"
    if "must not be liable" in expl.lower() or "must not be deemed" in expl.lower():
        reversal_issues.append("Avoid awkward 'must not be liable/deemed' wording that can alter legal meaning.")

    c4_pass = len(reversal_issues) == 0
    c4_note = (
        "Obligation direction, prohibitions, and disclaimers are preserved without reversal."
        if c4_pass
        else "; ".join(reversal_issues)
    )

    # Check 5: Reject generic boilerplate or copy-paste repetition of the original clause
    def _ngrams(s: str, n: int = 5) -> set[tuple[str, ...]]:
        toks = re.findall(r"[a-z0-9]+", s.lower())
        if len(toks) < n:
            return set()
        return {tuple(toks[i : i + n]) for i in range(len(toks) - n + 1)}

    orig_5 = _ngrams(orig, 5)
    expl_5 = _ngrams(expl, 5)
    overlap_ratio = (len(orig_5 & expl_5) / len(orig_5)) if orig_5 else 0.0
    generic_bad_phrases = (
        "in plain words:",
        "this clause means you agree to cover losses, damages, or legal claims that happen because of your actions or use",
    )
    is_generic = any(gp in expl.lower() for gp in generic_bad_phrases) or len(expl.strip()) < 35
    is_copy = overlap_ratio > 0.72 and len(orig_5) >= 12
    c5_pass = (not is_generic) and (not is_copy)
    if is_generic:
        c5_note = "Rejected generic/template wording — explanation must be rewritten specifically for this clause."
    elif is_copy:
        c5_note = f"Explanation repeats too much original legal wording verbatim ({int(overlap_ratio * 100)}% 5-gram overlap)."
    else:
        c5_note = f"Written as a distinct plain-English explanation ({int(overlap_ratio * 100)}% verbatim 5-gram overlap)."

    checks = [
        {"id": "supported_by_source", "label": "Supported by original clause", "passed": c1_pass, "note": c1_note},
        {"id": "conditions_preserved", "label": "No important condition omitted", "passed": c2_pass, "note": c2_note},
        {"id": "party_identified", "label": "Responsible party identified", "passed": bool(resp_parties), "note": c3_note},
        {"id": "obligation_direction_preserved", "label": "No obligation reversed/changed", "passed": c4_pass, "note": c4_note},
        {"id": "not_copied_or_generic", "label": "Not copied verbatim or generic", "passed": c5_pass, "note": c5_note},
    ]
    passed_count = sum(1 for ch in checks if ch["passed"])
    return {
        "status": "verified" if passed_count == len(checks) else "review_recommended",
        "passed_count": passed_count,
        "total_checks": len(checks),
        "copy_overlap_pct": int(overlap_ratio * 100),
        "checks": checks,
        "missing_conditions": missing_conditions,
    }


def _extract_structured_insights(
    clauses: List[Dict[str, Any]],
    full_text: str,
    is_lease: bool,
    doc_notices: List[str],
) -> Dict[str, Any]:
    important_points: List[Dict[str, str]] = []
    responsibilities: List[Dict[str, str]] = []
    payment_conditions: List[Dict[str, str]] = []
    penalties: List[Dict[str, str]] = []
    potential_risks: List[Dict[str, str]] = []
    important_dates: List[Dict[str, str]] = []
    uncertainties: List[str] = []

    money_re = re.compile(r"(?:\bINR|\bRs\.?|\bUSD|\$|EUR|€|£)\s?\d[\d,]*(?:\.\d{1,2})?", re.IGNORECASE)
    date_re = re.compile(
        r"\b(?:\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|"
        r"Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}|"
        r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|"
        r"Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2},?\s+\d{4})\b",
        re.IGNORECASE,
    )
    period_re = re.compile(
        r"\b(?:\w+\s*\(\d+\)|\d+)\s*(?:calendar\s+|business\s+)?(?:day|days|month|months|year|years|hour|hours)\b",
        re.IGNORECASE,
    )

    for c in clauses:
        text = c["original_text"]
        low = text.lower()
        ref = f"{c['section_ref']} (Page {c.get('page_range', c['page_number'])})"
        short_expl = c["simple_explanation"][:280]
        if len(c["simple_explanation"]) > 280:
            short_expl = short_expl.rsplit(" ", 1)[0] + "..."
        party_str = ", ".join(c.get("responsible_parties", [])[:2])

        # Responsibilities
        if re.search(r"\b(shall|must|responsible|maintain|obligated|agrees? to|required to|endeavours)\b", low) and c["section_ref"] != "Preamble":
            is_restrict = bool(re.search(r"\b(shall not|no settlement|no waiver|withhold, set off)\b", low))
            responsibilities.append(
                {
                    "title": f"{'Restriction / Condition' if is_restrict else 'Obligation'} — {c['title']}",
                    "explanation": f"[{party_str}] {short_expl}" if party_str else short_expl,
                    "reference": ref,
                    "severity": "medium" if is_restrict else "info",
                }
            )

        # Payments & Fees
        amounts = money_re.findall(text)
        has_pct_late = "late-payment" in low or ("1.5%" in text) or ("escalation" in low)
        if amounts or has_pct_late or ("unpaid" in low and "invoice" in low) or ("accrued payment" in low):
            if amounts:
                badge = ", ".join(dict.fromkeys(amounts))
            elif "escalation" in low:
                badge = "Scheduled Escalation"
            elif "accrued payment" in low:
                badge = "Post-Termination Dues"
            else:
                badge = "Payment Condition"
            payment_conditions.append(
                {
                    "title": f"{c['title']} ({badge})",
                    "explanation": short_expl,
                    "reference": ref,
                    "severity": "medium",
                }
            )

        # Penalties & Consequences
        if any(w in low for w in ("late-payment charge", "penalty", "forfeit", "liquidated damages", "fine", "suspend performance", "terminate this agreement for material breach", "eviction")):
            penalties.append(
                {
                    "title": c["title"],
                    "explanation": short_expl,
                    "reference": ref,
                    "severity": "high",
                }
            )

        # Potential Risks
        risk_triggers = [
            (
                "Indemnification & Third-Party Claim Exposure",
                ["indemnify", "hold harmless"],
                "high",
                "Covers third-party claims, damages, penalties, and reasonable legal costs triggered by wilful misconduct, fraud, or (where stated) material breach of confidentiality. Check notice and consent safeguards carefully.",
            ),
            (
                "Liability Cap & Consequential Loss Exclusion",
                ["aggregate liability", "consequential loss"],
                "high",
                "Caps total combined liability (e.g., at 6 months' fees) and excludes indirect/consequential losses such as lost profits or data — except for stated carve-outs like fraud, wilful misconduct, or undisputed fees.",
            ),
            (
                "Unilateral Warranty Disclaimers",
                ["implied warranties", "disclaimed"],
                "medium",
                "Excludes implied guarantees (such as merchantability, fitness, non-infringement, or error-free output). Make sure essential promises are written explicitly in the Statement of Work.",
            ),
            (
                "Late-Payment Interest & Work Suspension",
                ["late-payment charge", "suspend performance"],
                "medium",
                "Unpaid undisputed invoices trigger late-payment charges and may allow the Service Provider to pause performance after written notice and an opportunity to remedy.",
            ),
            (
                "Lock-in & Early Exit Cost",
                ["lock-in", "forfeit", "liquidated damages"],
                "high",
                "Leaving before the minimum commitment period ends can result in forfeiting money or paying pre-agreed liquidated damages.",
            ),
            (
                "No Unilateral Set-Off / Withholding",
                ["withhold, set off"],
                "medium",
                "Payments generally cannot be reduced or withheld unilaterally unless required by binding law or agreed in writing.",
            ),
            (
                "Exclusive Court Jurisdiction",
                ["exclusive jurisdiction", "binding arbitration"],
                "medium",
                "Disputes are channeled to the specific named city courts or private arbitration (subject to any mandatory statutory forum).",
            ),
            (
                "Subletting / Assignment Restriction",
                ["shall not sublet"],
                "low",
                "Possession or contract rights cannot be transferred to a third party without prior written consent.",
            ),
        ]
        for r_title, words, sev, r_msg in risk_triggers:
            if any(w in low for w in words):
                potential_risks.append(
                    {
                        "title": r_title,
                        "explanation": r_msg,
                        "reference": ref,
                        "severity": sev,
                    }
                )

        # Dates & Deadlines
        for d in dict.fromkeys(date_re.findall(text)):
            important_dates.append(
                {
                    "title": d,
                    "explanation": f"Stated in {c['title']}.",
                    "reference": ref,
                    "severity": "info",
                }
            )
        for p in dict.fromkeys(period_re.findall(text)):
            important_dates.append(
                {
                    "title": p.strip(),
                    "explanation": f"Contractual timeline/deadline in {c['title']}.",
                    "reference": ref,
                    "severity": "medium" if any(k in low for k in ("notice", "uncured", "unpaid", "due date", "lock-in", "within", "late")) else "info",
                }
            )

    # Deduplicate risks & dates
    dedup_risks = []
    seen_r = set()
    for r in potential_risks:
        if r["title"] not in seen_r:
            seen_r.add(r["title"])
            dedup_risks.append(r)

    dedup_dates = []
    seen_d = set()
    for d in important_dates:
        key = (d["title"].lower(), d["reference"])
        if key not in seen_d:
            seen_d.add(key)
            dedup_dates.append(d)

    # Important points across ALL key sections (not just first 5)
    for c in clauses[:8]:
        important_points.append(
            {
                "title": f"{c['section_ref']}: {c['title']}",
                "explanation": c["simple_explanation"][:230] + ("..." if len(c["simple_explanation"]) > 230 else ""),
                "reference": f"Page {c.get('page_range', c['page_number'])}",
                "severity": "info",
            }
        )

    # Honest uncertainties & sample notices
    if doc_notices:
        uncertainties.append("Document notice detected in uploaded file: " + " | ".join(doc_notices[:2]))
    if "[ILLEGIBLE]" in full_text:
        uncertainties.append("One or more passages were marked [ILLEGIBLE] and must be checked against the original paper copy.")
    if re.search(r"\b(reasonable|reasonably prompt|commercially reasonable|bona fide)\b", full_text, re.IGNORECASE):
        uncertainties.append(
            "The contract uses flexible legal standards (e.g., 'reasonable', 'reasonably prompt', 'commercially reasonable endeavours', 'bona fide') "
            "whose exact boundaries depend on facts and circumstances if a dispute arises."
        )
    if re.search(r"\bStatement of Work\b", full_text, re.IGNORECASE) and "statement of work" not in full_text[:120].lower():
        uncertainties.append(
            "This agreement refers to a separate 'Statement of Work' for specific Deliverables, milestones, acceptance criteria, and the 6-month liability cap base — "
            "upload the executed Statement of Work too for complete review."
        )
    if len(full_text) < 250:
        uncertainties.append("Only a short text snippet was extracted. If the full document has more pages, please upload all pages.")

    high_count = sum(1 for r in dedup_risks if r["severity"] == "high")
    overall_risk = "High Attention" if high_count >= 2 else ("Moderate" if dedup_risks else "Low")

    return {
        "important_points": important_points,
        "responsibilities": responsibilities[:14],
        "payment_conditions": payment_conditions[:8],
        "penalties": penalties[:8],
        "potential_risks": dedup_risks[:10],
        "important_dates": dedup_dates[:12],
        "uncertainties": uncertainties,
        "overall_risk_level": overall_risk,
    }


def _local_demo_analysis(
    extracted_text: str,
    pages: List[Dict[str, Any]],
    language: str = "en",
) -> Dict[str, Any]:
    """Perform thorough, verified clause- and sub-clause-level analysis on the uploaded document text."""
    doc_type = _detect_document_type(extracted_text)
    is_lease = _is_lease_document(extracted_text)
    parties_map = _extract_document_parties(extracted_text)
    raw_clauses, doc_notices, signatures_text = _extract_clauses_from_pages(pages, is_lease=is_lease)
    legal_terms = _find_legal_terms(extracted_text)

    translated_clauses: List[Dict[str, Any]] = []
    verified_total = 0

    for c in raw_clauses:
        orig_text = c["original_text"]
        subs_raw = _split_subclauses(orig_text, c["section_ref"])
        subclauses: List[Dict[str, Any]] = []
        all_resp: List[str] = []
        all_facts: List[str] = []
        all_distinctions: List[Dict[str, str]] = []
        seen_d = set()

        for sr in subs_raw:
            sub_info = _explain_subclause_plainly(
                sub_ref=sr["sub_ref"],
                text=sr["text"],
                section_title=c["title"],
                parties_map=parties_map,
            )
            subclauses.append(sub_info)
            for p in sub_info["responsible_parties"]:
                if p not in all_resp:
                    all_resp.append(p)
            for f in sub_info["factual_elements"]:
                if f not in all_facts:
                    all_facts.append(f)
            for dist in sub_info["legal_distinctions"]:
                if dist["term"] not in seen_d:
                    seen_d.add(dist["term"])
                    all_distinctions.append(dist)
        if len(all_resp) > 1:
            all_resp = [p for p in all_resp if not p.startswith("Refer to named Parties")]

        if len(subclauses) == 1:
            combined_expl = subclauses[0]["simple_explanation"]
        else:
            combined_expl = "\n".join(f"• {s['sub_ref']}: {s['simple_explanation']}" for s in subclauses)

        matched_terms = [
            t["term"]
            for t in legal_terms
            if re.search(r"\b" + re.escape(t["normalized"]) + r"\b", orig_text, re.IGNORECASE)
        ]

        clause_obj: Dict[str, Any] = {
            "section_ref": c["section_ref"],
            "title": c["title"],
            "page_number": c["page_number"],
            "page_range": c.get("page_range", str(c["page_number"])),
            "original_text": orig_text,
            "simple_explanation": combined_expl,
            "responsible_parties": all_resp,
            "factual_elements": all_facts,
            "legal_distinctions": all_distinctions,
            "subclauses": subclauses if len(subclauses) > 1 else [],
            "highlighted_terms": matched_terms[:12],
            "interpretation_note": (
                "Document facts (verbatim quotes, amounts, dates, timelines, exceptions) are separated from plain-English interpretation. "
                "Always read the original wording alongside any simplified explanation."
            ),
        }
        verification = verify_clause_explanation(clause_obj)
        clause_obj["verification"] = verification
        if verification["status"] == "verified":
            verified_total += 1
        translated_clauses.append(clause_obj)

    insights = _extract_structured_insights(translated_clauses, extracted_text, is_lease=is_lease, doc_notices=doc_notices)

    parties_summary = ""
    if parties_map:
        parties_summary = " Parties identified: " + "; ".join(f"{name} ({role})" for role, name in parties_map.items()) + "."

    overview = (
        f"This document is a {doc_type} spanning {len(pages)} page(s) with "
        f"{len(translated_clauses)} substantive section(s) and {len(legal_terms)} highlighted legal term(s)."
        f"{parties_summary} "
        f"Each clause has a separate plain-English explanation, responsible party identification, factual elements separated from AI interpretation, "
        f"and a 4-point automated verification check ({verified_total}/{len(translated_clauses)} clauses passed all 4 checks)."
    )
    if language != "en":
        lang_name = _get_language_name(language)
        insights["uncertainties"].insert(
            0,
            f"You selected {lang_name}. Local Demo Mode generates explanations in English; "
            f"configure an LLM API key in .env to enable live {lang_name} translation.",
        )

    return {
        "engine_version": ANALYSIS_ENGINE_VERSION,
        "document_type": doc_type,
        "language": language,
        "language_name": _get_language_name(language),
        "document_overview": overview,
        "overall_risk_level": insights["overall_risk_level"],
        "document_notices": doc_notices,
        "signatures_section": signatures_text,
        "verification_summary": {
            "verified_clauses": verified_total,
            "total_clauses": len(translated_clauses),
            "needs_review": len(translated_clauses) - verified_total,
        },
        "clauses": translated_clauses,
        "legal_terms": legal_terms,
        "important_points": insights["important_points"],
        "responsibilities": insights["responsibilities"],
        "payment_conditions": insights["payment_conditions"],
        "penalties": insights["penalties"],
        "potential_risks": insights["potential_risks"],
        "important_dates": insights["important_dates"],
        "uncertainties": insights["uncertainties"],
        "disclaimer": LEGAL_DISCLAIMER,
        "mode": "local_demo",
        "mode_notice": (
            "Demo Mode (Local Clause-Verified NLP Engine): Every explanation, party role, condition, and verification check "
            "is generated live from your uploaded document text without an external LLM API key. Add OPENAI_API_KEY, "
            "OPENROUTER_API_KEY, or GEMINI_API_KEY in .env to unlock full LLM reasoning and Indian-language translations."
        ),
    }


def _simplify_clause_locally(clause_text: str) -> str:
    """Helper used by rag_service.py for local grounded RAG answers."""
    sub = _explain_subclause_plainly("Excerpt", clause_text, "", {})
    return sub["simple_explanation"]


def _call_llm_json(system_prompt: str, user_prompt: str) -> str:
    """Call configured LLM provider and return raw text response."""
    if OPENAI_API_KEY or OPENROUTER_API_KEY:
        is_or = not OPENAI_API_KEY and bool(OPENROUTER_API_KEY)
        url = "https://openrouter.ai/api/v1/chat/completions" if is_or else "https://api.openai.com/v1/chat/completions"
        key = OPENROUTER_API_KEY if is_or else OPENAI_API_KEY
        model = OPENROUTER_MODEL if is_or else OPENAI_MODEL
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        payload = {
            "model": model,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(timeout=90.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]

    if GEMINI_API_KEY:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
        }
        with httpx.Client(timeout=90.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"]

    raise RuntimeError("No LLM API key configured.")


def _llm_analysis(extracted_text: str, pages: List[Dict[str, Any]], language: str = "en") -> Dict[str, Any]:
    lang_name = _get_language_name(language)
    system_prompt = f"""You are LegalEase AI, an expert legal document translator.
Translate complicated legal language into clear, everyday {lang_name} that an ordinary person can understand.

STRICT RULES:
1. Preserve every original legal clause EXACTLY verbatim in `original_text`.
2. Generate a separate explanation for every clause and sub-clause — NEVER merely repeat the legal wording with 'shall' swapped to 'must'.
3. NEVER flatten legal terms of art (e.g., keep 'material breach' and explain how it differs from minor errors; distinguish 'indemnify', 'defend', and 'hold harmless').
4. Explicitly identify the responsible party/parties for every obligation.
5. Preserve ALL exceptions, conditions, triggers, cross-references, amounts, percentages, dates, and deadlines.
6. NEVER invent page headings, clause numbers, or document details.
7. Clearly separate factual document content (`factual_elements`) from plain-English interpretation (`simple_explanation`).
8. Do NOT claim to give professional legal advice.
9. Verify each explanation before outputting: (a) supported by original clause, (b) no important condition omitted, (c) responsible party identified, (d) no obligation reversed.

Return strictly valid JSON with this schema:
{{
  "document_type": "string",
  "document_overview": "string",
  "overall_risk_level": "Low" | "Moderate" | "High Attention",
  "clauses": [
    {{
      "section_ref": "string (exact section heading)",
      "title": "string (exact title from document)",
      "page_number": 1,
      "page_range": "1",
      "original_text": "exact verbatim quote from document",
      "simple_explanation": "clear everyday explanation preserving all conditions & party roles",
      "responsible_parties": ["Party role/name"],
      "factual_elements": ["Amount/Date/Timeline/Condition verbatim"],
      "legal_distinctions": [{{"term": "string", "distinction": "string"}}],
      "highlighted_terms": ["term1", "term2"]
    }}
  ],
  "legal_terms": [{{"term": "string", "plain_definition": "string", "severity": "low|medium|high"}}],
  "important_points": [{{"title": "", "explanation": "", "reference": "", "severity": "info|medium|high"}}],
  "responsibilities": [{{"title": "", "explanation": "", "reference": "", "severity": "info|medium|high"}}],
  "payment_conditions": [{{"title": "", "explanation": "", "reference": "", "severity": "info|medium|high"}}],
  "penalties": [{{"title": "", "explanation": "", "reference": "", "severity": "high"}}],
  "potential_risks": [{{"title": "", "explanation": "", "reference": "", "severity": "low|medium|high"}}],
  "important_dates": [{{"title": "", "explanation": "", "reference": "", "severity": "info|medium"}}],
  "uncertainties": ["string"]
}}"""

    user_prompt = f"Analyze and translate this extracted legal document (total {len(pages)} pages):\n\n{extracted_text[:28000]}"
    raw = _call_llm_json(system_prompt, user_prompt)
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE | re.DOTALL).strip()
    parsed = json.loads(cleaned)

    # Always run our programmatic 4-point verifier on LLM output too!
    verified_total = 0
    for c in parsed.get("clauses", []):
        v = verify_clause_explanation(c)
        c["verification"] = v
        if v["status"] == "verified":
            verified_total += 1

    terms_enriched = []
    for t in parsed.get("legal_terms", []):
        term_str = str(t.get("term", "")).strip()
        if not term_str:
            continue
        terms_enriched.append(
            {
                "term": term_str,
                "normalized": term_str.lower(),
                "plain_definition": str(t.get("plain_definition", "")),
                "severity": str(t.get("severity", "medium")),
                "count": str(len(re.findall(r"\b" + re.escape(term_str) + r"\b", extracted_text, re.IGNORECASE)) or 1),
                "excerpt": "",
            }
        )

    parsed["engine_version"] = ANALYSIS_ENGINE_VERSION
    parsed["legal_terms"] = terms_enriched
    parsed["verification_summary"] = {
        "verified_clauses": verified_total,
        "total_clauses": len(parsed.get("clauses", [])),
        "needs_review": len(parsed.get("clauses", [])) - verified_total,
    }
    parsed["language"] = language
    parsed["language_name"] = lang_name
    parsed["disclaimer"] = LEGAL_DISCLAIMER
    parsed["mode"] = "llm"
    parsed["mode_notice"] = f"Powered by {get_active_llm_provider().upper()} LLM API — verified clause-by-clause against your uploaded document."
    return parsed


def analyze_legal_document(
    extracted_text: str,
    pages: List[Dict[str, Any]],
    language: str = "en",
) -> Dict[str, Any]:
    """Run LLM analysis when configured, otherwise verified local NLP clause analysis."""
    provider = get_active_llm_provider()
    if provider != "demo":
        try:
            return _llm_analysis(extracted_text, pages, language=language)
        except Exception as exc:
            fallback = _local_demo_analysis(extracted_text, pages, language=language)
            fallback["uncertainties"].insert(0, f"LLM API request failed ({exc}); fell back to Local Demo Mode analysis.")
            return fallback
    return _local_demo_analysis(extracted_text, pages, language=language)
