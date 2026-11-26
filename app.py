import csv
import html
import io
import re
from datetime import datetime
from urllib.parse import urlparse

import requests
import streamlit as st
from dotenv import load_dotenv

try:
    from ddgs import DDGS
except Exception:
    DDGS = None

load_dotenv()

st.set_page_config(
    page_title="TrustLens AI",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------- DESIGN --------------------
st.markdown("""
<style>
.stApp { background:#0b1020 !important; color:#edf2ff !important; }
.main .block-container { max-width:1200px; padding-top:2rem; padding-bottom:3rem; }
[data-testid="stSidebar"], [data-testid="stSidebar"] > div {
    background:#111a30 !important; border-right:1px solid #293653 !important;
}
[data-testid="stSidebar"] * { color:#edf2ff !important; }
.stApp, .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3,
.stApp h4, .stApp li, [data-testid="stMarkdownContainer"],
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
[data-testid="stCaptionContainer"] { color:#edf2ff !important; }
.hero {
    padding:30px; border:1px solid #293653; border-radius:18px;
    background:linear-gradient(120deg,#172f58,#11182b);
    color:#edf2ff !important; overflow-wrap:anywhere;
}
.hero h1 { color:#fff !important; font-size:clamp(2rem,4vw,3rem); }
.hero h3 { color:#dbeafe !important; }
.hero p { color:#cbd5e1 !important; line-height:1.6; }
div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea,
.stTextInput input, .stTextArea textarea {
    background:#142b50 !important; color:#fff !important;
    -webkit-text-fill-color:#fff !important; border:1px solid #3478d4 !important;
    border-radius:10px !important; caret-color:#fff !important;
}
input::placeholder, textarea::placeholder {
    color:#c4d7f5 !important; -webkit-text-fill-color:#c4d7f5 !important; opacity:1 !important;
}
div[data-baseweb="select"] > div, div[data-baseweb="select"] input {
    background:#142b50 !important; color:#fff !important;
    -webkit-text-fill-color:#fff !important; border-color:#3478d4 !important;
}
ul[data-testid="stSelectboxVirtualDropdown"] { background:#142b50 !important; }
li[role="option"] { color:#fff !important; }
div[data-testid="stAlert"] {
    background:#142b50 !important; color:#fff !important;
    border:1px solid #3478d4 !important; border-radius:10px !important;
    box-shadow:none !important;
}
div[data-testid="stAlert"] > div,
div[data-testid="stAlert"] [data-testid="stMarkdownContainer"] {
    background:transparent !important; border:0 !important;
    box-shadow:none !important; color:#fff !important;
}
div[data-testid="stAlert"] p, div[data-testid="stAlert"] span,
div[data-testid="stAlert"] div { color:#fff !important; }
div[data-testid="stMetric"] {
    background:#142b50 !important; padding:15px !important;
    border:1px solid #3478d4 !important; border-radius:12px !important;
}
[data-testid="stMetricLabel"], [data-testid="stMetricValue"],
[data-testid="stMetricDelta"] { color:#fff !important; }
.source-card {
    padding:18px; border:1px solid #3478d4; border-radius:12px;
    margin:12px 0 6px; background:#142b50 !important;
    color:#edf2ff !important; overflow-wrap:anywhere;
}
.source-card h4 { color:#93c5fd !important; margin:0 0 10px; }
.source-card p { color:#eaf2ff !important; line-height:1.6; margin:6px 0; }
.source-meta { color:#c4d7f5 !important; font-size:.88rem; }
[data-testid="stExpander"] {
    background:#142b50 !important; border:1px solid #3478d4 !important; border-radius:10px !important;
}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary span { color:#fff !important; }
.stButton > button, .stDownloadButton > button {
    background:#1769d2 !important; color:#fff !important;
    border:1px solid #3b82f6 !important; border-radius:9px !important;
    font-weight:600 !important; min-height:44px;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    background:#0f55b5 !important; border-color:#60a5fa !important;
}
a { color:#60a5fa !important; }
hr { border-color:#344563 !important; }
</style>
""", unsafe_allow_html=True)

# -------------------- SOURCE REFERENCE DATA --------------------
RECOGNIZED_DOMAINS = {
    "reuters.com": "International news agency",
    "apnews.com": "International news agency",
    "bbc.com": "Public-service broadcaster",
    "bbc.co.uk": "Public-service broadcaster",
    "who.int": "Intergovernmental health organization",
    "un.org": "Intergovernmental organization",
    "nasa.gov": "Government science agency",
    "nih.gov": "Government health research agency",
    "ncbi.nlm.nih.gov": "Biomedical research database",
    "pubmed.ncbi.nlm.nih.gov": "Biomedical literature database",
    "nature.com": "Scientific publisher",
    "science.org": "Scientific publisher",
    "fda.gov": "Government health regulator",
    "mayoclinic.org": "Medical institution",
    "health.harvard.edu": "Academic health publisher",
    "harvard.edu": "University domain",
    "ourworldindata.org": "Research and data publication",
    "britannica.com": "Reference publisher",
    "theguardian.com": "News publisher",
    "cdc.gov": "Government public-health agency",
    "europa.eu": "European Union institutional domain",
    "gov.uk": "UK government domain",
    "springer.com": "Academic publisher",
    "springeropen.com": "Open-access academic publisher",
    "sciencedirect.com": "Academic publishing platform",
    "elsevier.com": "Academic publisher",
    "wiley.com": "Academic publisher",
    "tandfonline.com": "Academic publisher",
    "journals.plos.org": "Open-access scientific publisher",
    "frontiersin.org": "Open-access academic publisher",
    "mdpi.com": "Academic publisher",
    "jamanetwork.com": "Medical journal publisher",
    "nejm.org": "Medical journal publisher",
    "bmj.com": "Medical journal publisher",
    "academic.oup.com": "Academic publisher",
    "cureus.com": "Medical journal publisher",
    "scitepress.org": "Academic publisher",
    "taylorfrancis.com": "Academic publisher",
    "linkinghub.elsevier.com": "Academic publisher",
}

STOPWORDS = {
    "this", "that", "with", "from", "have", "has", "are", "was", "were",
    "the", "and", "for", "used", "into", "their", "they", "about", "which",
    "while", "using", "assist", "been", "being", "what", "when", "where",
    "will", "would", "could", "should", "there", "here", "than", "then",
    "also", "such", "some", "more", "most", "very", "your", "yourself",
    "can", "may", "might", "not", "but", "its", "it", "how", "why",
}
SUPPORT_CUES = {
    "supports", "support", "confirmed", "confirms", "evidence", "demonstrates",
    "shows", "found", "findings", "associated", "effective", "improves",
    "benefit", "benefits", "increase", "increased", "reduces", "reduced",
}
CONTRAST_CUES = {
    "contradicts", "contrary", "however", "false", "not", "no evidence",
    "disputes", "disputed", "ineffective", "unproven", "debunked", "decline",
    "decreased", "doesn't", "cannot", "unable",
}
DOI_HOSTS = {"doi.org", "dx.doi.org"}

# -------------------- CORE HELPERS --------------------
def clean_text(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def extract_claims(text):
    """Split input into sentence-like claims; preserve a single short claim."""
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [clean_text(part) for part in parts if clean_text(part)][:8]


def domain_of(url):
    try:
        host = (urlparse(url).hostname or "").lower().removeprefix("www.")
        return host
    except Exception:
        return ""


def resolve_publisher_url(url):
    """Follow a DOI link to its publisher landing page when network access permits."""
    if domain_of(url) not in DOI_HOSTS:
        return url, domain_of(url), False
    try:
        response = requests.get(
            url, allow_redirects=True, timeout=7,
            headers={"User-Agent": "TrustLensAI/1.1 (educational prototype)"}
        )
        final_url = response.url or url
        final_domain = domain_of(final_url)
        if final_domain and final_domain not in DOI_HOSTS:
            return final_url, final_domain, True
    except requests.RequestException:
        pass
    return url, "DOI publisher unresolved", False


PUBLISHER_DOMAIN_GROUPS = {
    "springer.com": "Springer Nature",
    "springeropen.com": "Springer Nature",
    "cureus.com": "Springer Nature",
    "elsevier.com": "Elsevier",
    "sciencedirect.com": "Elsevier",
    "taylorfrancis.com": "Taylor & Francis Group",
    "tandfonline.com": "Taylor & Francis Group",
    "wiley.com": "Wiley",
    "nature.com": "Springer Nature",
    "scitepress.org": "SCITEPRESS",
    "mdpi.com": "MDPI",
    "frontiersin.org": "Frontiers",
    "journals.plos.org": "Public Library of Science",
    "jamanetwork.com": "JAMA Network",
    "bmj.com": "BMJ",
    "nejm.org": "Massachusetts Medical Society",
    "academic.oup.com": "Oxford University Press",
}

def normalize_publisher(publisher, domain=""):
    """Return a conservative publisher/group label; unknown hosts stay unverified."""
    raw = clean_text(publisher)
    low = raw.lower()
    if any(term in low for term in (
        "springer", "springer nature", "cureus"
    )):
        return "Springer Nature", "Crossref publisher metadata"
    if "elsevier" in low:
        return "Elsevier", "Crossref publisher metadata"
    if "crc press" in low or "taylor & francis" in low or "taylor and francis" in low:
        return "Taylor & Francis Group", "Crossref publisher metadata"
    if "scitepress" in low:
        return "SCITEPRESS", "Crossref publisher metadata"
    if "wiley" in low:
        return "Wiley", "Crossref publisher metadata"
    if "oxford university press" in low:
        return "Oxford University Press", "Crossref publisher metadata"
    if "public library of science" in low or low == "plos":
        return "Public Library of Science", "Crossref publisher metadata"
    if "frontiers" in low:
        return "Frontiers", "Crossref publisher metadata"
    if raw:
        return raw, "Crossref publisher metadata"
    host = (domain or "").lower().removeprefix("www.")
    for known_domain, group in PUBLISHER_DOMAIN_GROUPS.items():
        if host == known_domain or host.endswith("." + known_domain):
            return group, "Recognized publisher-domain mapping"
    return "Publisher identity unverified", "No reliable publisher metadata"

def source_profile(domain):
    domain = (domain or "").lower().removeprefix("www.")
    if not domain or domain == "DOI publisher unresolved":
        return {
            "status": "Publisher not resolved",
            "category": "DOI record",
            "note": "The DOI link could not be resolved to a publisher domain. Open the DOI and verify the publisher.",
        }
    for known_domain, category in RECOGNIZED_DOMAINS.items():
        if domain == known_domain or domain.endswith("." + known_domain):
            return {
                "status": "Recognized domain",
                "category": category,
                "note": "Listed in the TrustLens reference list; this is not an endorsement. Verify the specific article and author.",
            }
    suffix = domain.rsplit(".", 1)[-1] if "." in domain else ""
    if suffix in {"gov", "edu", "ac"}:
        return {
            "status": "Institutional domain signal",
            "category": "Government / education-style domain",
            "note": "Domain suffix is an initial signal, not proof of article quality or authenticity.",
        }
    return {
        "status": "Needs independent verification",
        "category": "Not in reference list",
        "note": "Check the publisher, author, date, citations and original evidence.",
    }


def tokenize(text):
    return {
        word for word in re.findall(r"\b[a-zA-Z]{4,}\b", text.lower())
        if word not in STOPWORDS
    }


def keyword_overlap(claim, evidence):
    claim_words = tokenize(claim)
    evidence_words = tokenize(evidence)
    if not claim_words:
        return 0.0
    return round(len(claim_words & evidence_words) / len(claim_words) * 100, 1)


def assess_evidence(claim, title, snippet, overlap):
    """A transparent text-cue heuristic, not semantic verification."""
    text = f"{title} {snippet}".lower()
    support_hits = sorted(word for word in SUPPORT_CUES if word in text)
    contrast_hits = sorted(word for word in CONTRAST_CUES if word in text)
    if overlap < 15:
        label = "Low topical match"
        explanation = "Few claim keywords appear in this result."
    elif contrast_hits and len(contrast_hits) >= len(support_hits):
        label = "Possible contrasting language"
        explanation = "A contrast cue was detected; read the full source to interpret context."
    elif support_hits:
        label = "Possibly relevant / supportive wording"
        explanation = "Support-related wording was detected; this does not prove the claim."
    else:
        label = "Related / unclear"
        explanation = "The result shares topic terms, but its position on the claim is unclear."
    return label, explanation, support_hits, contrast_hits


def build_search_queries(query):
    words = [
        word for word in re.findall(r"[a-zA-Z0-9'-]{3,}", query)
        if word.lower() not in STOPWORDS
    ]
    candidates = [clean_text(query), " ".join(words[:8])]
    unique = []
    for item in candidates:
        if item and item.lower() not in {x.lower() for x in unique}:
            unique.append(item)
    return unique


def search_ddgs(query, limit=6):
    results, errors = [], []
    if DDGS is None:
        return results, ["DDGS package is not installed."]
    for search_query in build_search_queries(query):
        try:
            with DDGS(timeout=8) as ddgs:
                items = ddgs.text(search_query, max_results=max(limit + 2, 8))
            for item in items:
                url = clean_text(item.get("href", ""))
                title = clean_text(item.get("title", ""))
                snippet = clean_text(item.get("body", ""))
                if not url.startswith(("http://", "https://")) or not title:
                    continue
                host = (urlparse(url).hostname or "").lower()
                if "duckduckgo.com" in host:
                    continue
                canonical = url.split("#")[0].rstrip("/")
                if any(x["url"].split("#")[0].rstrip("/") == canonical for x in results):
                    continue
                results.append({
                    "title": title, "url": url,
                    "snippet": snippet or "No description available from the search provider.",
                    "provider": "DuckDuckGo search",
                })
                if len(results) >= limit:
                    return results, errors
            if results:
                return results, errors
        except Exception as exc:
            errors.append(f"DDGS: {str(exc)[:250]}")
    return results, errors


def search_crossref(query, limit=6):
    """Academic-paper fallback using Crossref's public works API."""
    results, errors = [], []
    endpoint = "https://api.crossref.org/works"
    params = {
        "query": query, "rows": limit,
        "select": "title,URL,abstract,publisher,published,author,container-title,type",
    }
    headers = {"User-Agent": "TrustLensAI/1.1 (educational evidence discovery prototype)"}
    try:
        response = requests.get(endpoint, params=params, headers=headers, timeout=18)
        response.raise_for_status()
        items = response.json().get("message", {}).get("items", [])
        for item in items:
            title_list = item.get("title") or []
            title = clean_text(title_list[0] if title_list else "")
            doi_url = clean_text(item.get("URL", ""))
            if not title or not doi_url.startswith("http"):
                continue

            abstract = item.get("abstract") or ""
            abstract = html.unescape(clean_text(re.sub(r"<[^>]+>", " ", abstract)))
            publisher = clean_text(item.get("publisher", ""))
            journal_list = item.get("container-title") or []
            journal = clean_text(journal_list[0] if journal_list else "")
            date_parts = item.get("published", {}).get("date-parts", [[]])
            year = str(date_parts[0][0]) if date_parts and date_parts[0] else ""
            author_list = item.get("author") or []
            authors = []
            for author in author_list[:3]:
                name = clean_text(" ".join(x for x in [author.get("given"), author.get("family")] if x))
                if name:
                    authors.append(name)

            publisher_url, publisher_domain, resolved = resolve_publisher_url(doi_url)
            details = []
            if journal:
                details.append(f"Publication: {journal}")
            if publisher:
                details.append(f"Publisher: {publisher}")
            if year:
                details.append(f"Year: {year}")
            if authors:
                details.append("Authors: " + ", ".join(authors))
            snippet = abstract[:900] if abstract else (
                "Crossref returned this scholarly record without an abstract. Open the original record for details."
            )
            if details:
                snippet += " | " + " | ".join(details)

            results.append({
                "title": title,
                "url": publisher_url if resolved else doi_url,
                "doi_url": doi_url,
                "snippet": snippet,
                "provider": "Crossref scholarly records",
                "domain": publisher_domain,
                "publisher_resolved": resolved,
                "publisher_name": publisher,
                "publisher_group": normalize_publisher(publisher, publisher_domain)[0],
                "publisher_group_basis": normalize_publisher(publisher, publisher_domain)[1],
            })
    except Exception as exc:
        errors.append(f"Crossref: {str(exc)[:300]}")
    return results, errors


def search_web(query, limit=6):
    results, errors = search_ddgs(query, limit=limit)
    if results:
        return results[:limit], errors
    academic_results, academic_errors = search_crossref(query, limit=limit)
    errors.extend(academic_errors)
    if academic_results:
        return academic_results[:limit], errors
    return [], errors


def analyze_claims(claims):
    all_results, search_errors = [], []
    for claim in claims:
        results, errors = search_web(claim, limit=6)
        search_errors.extend(errors)
        for result in results:
            domain = result.get("domain") or domain_of(result["url"])
            profile = source_profile(domain)
            overlap = keyword_overlap(claim, result["title"] + " " + result["snippet"])
            label, explanation, support_hits, contrast_hits = assess_evidence(
                claim, result["title"], result["snippet"], overlap
            )
            publisher_group, publisher_basis = normalize_publisher(
                result.get("publisher_name", ""), domain
            )
            result.update({
                "claim": claim, "domain": domain,
                "publisher_group": result.get("publisher_group") or publisher_group,
                "publisher_group_basis": result.get("publisher_group_basis") or publisher_basis,
                "source_status": profile["status"],
                "source_category": profile["category"],
                "source_note": profile["note"],
                "overlap": overlap, "evidence_label": label,
                "evidence_explanation": explanation,
                "support_cues": support_hits, "contrast_cues": contrast_hits,
            })
            all_results.append(result)
    return all_results, search_errors


def results_to_csv(results):
    output = io.StringIO()
    fields = [
        "claim", "title", "url", "doi_url", "domain", "publisher_name",
        "publisher_group", "publisher_group_basis", "snippet", "provider",
        "source_status", "source_category", "overlap", "evidence_label",
        "evidence_explanation",
    ]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for result in results:
        writer.writerow({field: result.get(field, "") for field in fields})
    return output.getvalue().encode("utf-8-sig")


# -------------------- SIDEBAR --------------------
with st.sidebar:
    st.markdown("""
    <h2 style="color:#fff;font-size:27px;margin-bottom:5px">🔎 TrustLens AI</h2>
    <p style="color:#aab7d0;font-size:14px;margin-top:0">Evidence Transparency Engine</p>
    """, unsafe_allow_html=True)
    st.divider()
    st.markdown("### ABOUT PROJECT")
    st.write(
        "An evidence-discovery platform that helps users inspect claims, "
        "explore related information and review source context."
    )
    st.divider()
    st.markdown("### KEY FEATURES")
    st.markdown(
        "- Claim extraction\n"
        "- Web evidence discovery\n"
        "- Academic evidence fallback\n"
        "- Publisher-domain inspection\n"
        "- Evidence relevance cues\n"
        "- Independent-domain comparison\n"
        "- CSV evidence export"
    )
    st.divider()
    st.caption(
        "Educational prototype. Domain labels and text cues are preliminary "
        "signals, not endorsements or fact-check verdicts."
    )

# -------------------- MAIN UI --------------------
st.markdown("""
<div class="hero">
    <h1>🔎 TrustLens AI</h1>
    <h3>An Evidence Transparency Engine</h3>
    <p>Discover related information, inspect publishers and understand uncertainty.</p>
</div>
""", unsafe_allow_html=True)

st.write("")
st.subheader("Analyze a Claim")
input_text = st.text_area(
    "Enter a claim or news statement",
    height=145,
    placeholder="Example: Artificial intelligence is used in healthcare to assist doctors in medical diagnosis.",
)
analyze = st.button("🔍 Analyze Evidence", use_container_width=True)

if analyze:
    if not clean_text(input_text):
        st.warning("Please enter a claim first.")
        st.session_state.pop("trustlens_results", None)
        st.session_state.pop("trustlens_claims", None)
    else:
        claims = extract_claims(input_text)
        if not claims:
            st.warning("No readable claim was found. Please enter a sentence.")
        else:
            with st.spinner("Searching web sources and scholarly records..."):
                results, errors = analyze_claims(claims)
            st.session_state["trustlens_results"] = results
            st.session_state["trustlens_claims"] = claims
            st.session_state["trustlens_errors"] = errors
            st.session_state["trustlens_timestamp"] = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

# Keep results visible after Streamlit reruns.
if st.session_state.get("trustlens_claims") is not None:
    claims = st.session_state["trustlens_claims"]
    all_results = st.session_state.get("trustlens_results", [])
    errors = st.session_state.get("trustlens_errors", [])

    st.divider()
    st.subheader("📌 Extracted Claims")
    for index, claim in enumerate(claims, 1):
        st.markdown(f"**{index}.** {html.escape(claim)}")

    unique_domains = {
        item["domain"] for item in all_results
        if item.get("domain") and item["domain"] != "DOI publisher unresolved"
    }
    recognized_domains = {
        item["domain"] for item in all_results
        if item["source_status"] == "Recognized domain"
    }
    unresolved_dois = sum(1 for item in all_results if not item.get("publisher_resolved", True))
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Claims Extracted", len(claims))
    col2.metric("Evidence Results", len(all_results))
    col3.metric("Publisher Domains", len(unique_domains))
    col4.metric("Recognized Domains", len(recognized_domains))

    st.divider()
    st.subheader("🌐 Evidence Discovery")
    if all_results:
        for index, result in enumerate(all_results, 1):
            safe_title = html.escape(result["title"])
            safe_snippet = html.escape(result["snippet"])
            safe_domain = html.escape(result["domain"])
            safe_status = html.escape(result["source_status"])
            safe_category = html.escape(result["source_category"])
            safe_label = html.escape(result["evidence_label"])
            safe_explanation = html.escape(result["evidence_explanation"])
            safe_note = html.escape(result["source_note"])
            safe_provider = html.escape(result.get("provider", ""))
            safe_publisher = html.escape(result.get("publisher_group", "Publisher identity unverified"))
            safe_publisher_basis = html.escape(result.get("publisher_group_basis", ""))
            safe_url = html.escape(result["url"], quote=True)

            st.markdown(f"""
            <div class="source-card">
                <h4>{index}. {safe_title}</h4>
                <p>{safe_snippet}</p>
                <p class="source-meta">
                    <b>Publisher domain:</b> {safe_domain}<br>
                    <b>Publisher / organization:</b> {safe_publisher}<br>
                    <b>Publisher identification:</b> {safe_publisher_basis}<br>
                    <b>Search provider:</b> {safe_provider}<br>
                    <b>Source signal:</b> {safe_status}<br>
                    <b>Publisher category:</b> {safe_category}<br>
                    <b>Keyword overlap:</b> {result['overlap']}%<br>
                    <b>Evidence cue:</b> {safe_label}<br>
                    {safe_explanation}<br>{safe_note}
                </p>
            </div>
            """, unsafe_allow_html=True)
            st.markdown(f"[Open original source]({safe_url})")
            if result.get("doi_url") and result["doi_url"] != result["url"]:
                st.caption(f"DOI record: {result['doi_url']}")

        st.subheader("🔗 Independent Publisher Comparison")
        domain_counts = {}
        publisher_counts = {}
        unverified_publisher_records = 0
        for item in all_results:
            domain = item.get("domain", "")
            if domain and domain != "DOI publisher unresolved":
                domain_counts[domain] = domain_counts.get(domain, 0) + 1
            publisher = item.get("publisher_group", "Publisher identity unverified")
            if publisher == "Publisher identity unverified":
                unverified_publisher_records += 1
            else:
                publisher_counts[publisher] = publisher_counts.get(publisher, 0) + 1

        st.write(
            f"Found **{len(domain_counts)} resolved hostnames** across "
            f"**{len(all_results)} evidence records**."
        )
        st.write(
            f"Identified **{len(publisher_counts)} publisher organizations/groups** "
            "using Crossref publisher metadata or a limited domain reference map."
        )
        if publisher_counts:
            for publisher, count in sorted(
                publisher_counts.items(), key=lambda pair: pair[1], reverse=True
            ):
                st.markdown(f"- **{html.escape(publisher)}:** {count} record(s)")
        if unverified_publisher_records:
            st.caption(
                f"{unverified_publisher_records} record(s) have an unresolved publisher identity "
                "and are not counted as independent publishers. A hosting platform or DOI hostname "
                "is not automatically treated as the publisher."
            )
        if len(publisher_counts) >= 2:
            st.success(
                "More than one publisher organization is represented. This is a publisher-level "
                "comparison signal only; it does not prove that the sources are editorially or "
                "evidentially independent."
            )
        elif publisher_counts:
            st.warning(
                "Only one publisher organization could be identified. Look for additional "
                "independent publishers before drawing conclusions."
            )
        else:
            st.warning(
                "Publisher organizations could not be reliably identified. Open the original "
                "records and verify publisher details manually."
            )

        st.download_button(
            "⬇️ Download Evidence Report (CSV)",
            data=results_to_csv(all_results),
            file_name="trustlens_evidence_report.csv",
            mime="text/csv",
            use_container_width=True,
        )
    else:
        st.warning(
            "No search results were returned. Check your internet connection and retry. "
            "TrustLens does not generate fake evidence."
        )
        if errors:
            with st.expander("Technical search details"):
                for error in errors[-4:]:
                    st.caption(clean_text(error)[:500])

    st.divider()
    st.subheader("🧭 Evidence Quality Summary")
    if all_results:
        cue_counts = {}
        for item in all_results:
            cue_counts[item["evidence_label"]] = cue_counts.get(item["evidence_label"], 0) + 1
        for label, count in sorted(cue_counts.items(), key=lambda pair: pair[1], reverse=True):
            st.write(f"- **{label}:** {count}")
        st.caption(
            "These labels are generated using simple keyword and wording cues. "
            "They are not an AI semantic judgment and do not establish support or contradiction."
        )
    else:
        st.info("Evidence quality cannot be assessed because no search results were found.")

    st.divider()
    st.subheader("⚖️ Transparency Assessment")
    st.warning(
        "**REQUIRES HUMAN REVIEW** — Search results, domain recognition and keyword "
        "overlap do not establish whether a claim is true or false. Open original sources, "
        "check publication dates and authors, and compare independent evidence."
    )
    st.caption(f"Analysis generated on {st.session_state.get('trustlens_timestamp', '')}")
    st.info(
        "TrustLens AI is an educational evidence-discovery prototype, not a certified "
        "fact-checker. Domain recognition is a limited reference list, not a trust score. "
        "Always verify original sources and context."
    )
