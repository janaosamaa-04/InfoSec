"""
Cybersecurity Audit Checklist - starter app (Streamlit)

Keep these three files in the same folder:
  app.py            <- this file (the app)
  checklist.csv     <- your items, one row per item (the data)
  requirements.txt  <- list of Python packages (needed when you put it online)

Run it on your own computer:   streamlit run app.py
"""

import html
import json
import os

import pandas as pd
import streamlit as st

# ----------------------------------------------------------------------
# 1. SETTINGS - change these only if your team uses different wording
# ----------------------------------------------------------------------
CLIENT_PROFILE = 'For this academic audit, NOOJ is assumed to be an Egypt-based retail business with an e-commerce website and physical stores serving primarily Egypt. Customers create accounts, browse products, place orders and pay by card online or at store terminals. A merchant-managed online payment page is assumed to send card details directly to a PCI DSS-compliant payment service provider; NOOJ retains order records and transaction references rather than full card numbers or card security codes. The website and supporting systems are assumed to use cloud hosting, managed databases, backups and third-party services. The audit covers customer data, payment security, identity, network security, providers and continuity during peak sales. A mobile app is outside the assumed scope unless confirmed. Confirm the payment integration, data flows, provider responsibility matrix, and applicable PCI DSS requirements with the client and acquirer; outsourcing does not automatically eliminate PCI obligations. These are working assumptions for the academic exercise, not verified facts about a real company.'

CSV_PATH = "checklist.csv"       # your items
STATUS_PATH = "statuses.json"    # where live statuses are saved (survives a page refresh)

# Statuses are stored in English; Arabic is only used for display.
STATUSES = ["Not yet asked", "Satisfied", "Partially satisfied", "Not satisfied", "N/A"]
DONE_STATUSES = ["Satisfied", "N/A"]                      # hidden by "hide completed items"
GAP_STATUSES = ["Partially satisfied", "Not satisfied"]   # these go on the gap list

# The ONLY words allowed in the CSV columns "risk" and "urgency".
# The number decides the sort order of the gap list (0 = first).
RISK_ORDER = {"High": 0, "Medium": 1, "Low": 2}
URGENCY_ORDER = {"Immediate": 0, "1-2 Weeks": 1, "1 Month": 2, "1-3 Months": 3, "3-6 Months": 4}

# Gap list order: urgency first, then risk. To put risk first, swap the two names.
SORT_ORDER = ["_urgency", "_risk", "item_id"]

REQUIRED_COLUMNS = [
    "item_id", "section", "standard_control", "audit_question",
    "action_items", "risk", "urgency", "justification",
]
# Optional columns the app uses if they exist:
#   title, rating_basis, escalation_trigger, member
#   evidence_to_request, owner, clause_excerpt
#   reference_link (several links separated by ' | ')
#   section_ar, audit_question_ar, action_items_ar, justification_ar  (Arabic bonus)

# ----------------------------------------------------------------------
# 2. TEXT FOR THE ENGLISH / ARABIC SWITCH (bonus)
#    Have an Arabic speaker on your team proofread the Arabic labels.
# ----------------------------------------------------------------------
TEXT = {
    "en": {
        "title": "Cybersecurity Audit Checklist",
        "tab_overview": "Overview", "tab_checklist": "Checklist", "tab_gaps": "Gap list",
        "section_filter": "Domain", "all": "All domains",
        "hide_done": "Hide completed items", "reset": "Reset all statuses",
        "question": "Audit question", "actions": "Action items",
        "risk": "Risk", "urgency": "Urgency", "standard": "Standard & control",
        "why": "Justification", "evidence": "Evidence to request",
        "owner": "Responsible owner", "source": "Source text", "status": "Status",
        "open_link": "Open the standard", "no_gaps": "No unresolved items yet.",
        "download": "Download gap list (CSV)", "done_count": "Completed items",
        "gap_intro": "Unresolved items, most urgent first.",
        "no_items": "No items match these filters.",
        "m_assessed": "Assessed", "m_gaps": "Gaps (unresolved)", "m_pending": "Not yet asked",
        "assessed": "assessed", "completed": "completed", "gaps": "gaps",
        "overview_note": "Completed = Satisfied or N/A. Items marked Partially satisfied or Not satisfied are gaps and appear in the Gap list tab.",
        "escalation": "Escalation trigger", "basis": "Rating basis",
        "source_links": "Source links", "source_clause": "Source & control summary",
        "status_tip": "Set this after you and the client agree. Items marked Partially satisfied or Not satisfied go on the Gap list.",
        "basis_tip": "The assumption behind the risk rating: a minor gap. Worse findings are handled by the escalation trigger.",
        "escalation_tip": "If this condition is found, begin immediate investigation and containment as appropriate; record the escalated priority separately.",
    },
    "ar": {
        "title": "قائمة تدقيق الأمن السيبراني",
        "tab_overview": "نظرة عامة", "tab_checklist": "قائمة البنود", "tab_gaps": "قائمة الفجوات",
        "section_filter": "المجال", "all": "كل المجالات",
        "hide_done": "إخفاء البنود المكتملة", "reset": "إعادة تعيين كل الحالات",
        "question": "سؤال التدقيق", "actions": "الإجراءات المطلوبة",
        "risk": "الخطورة", "urgency": "الاستعجال", "standard": "المعيار والضابط",
        "why": "المبرر", "evidence": "الدليل المطلوب",
        "owner": "الجهة المسؤولة", "source": "نص المعيار", "status": "الحالة",
        "open_link": "فتح المعيار", "no_gaps": "لا توجد بنود غير مستوفاة حتى الآن.",
        "download": "تحميل قائمة الفجوات (CSV)", "done_count": "البنود المكتملة",
        "gap_intro": "البنود غير المستوفاة، مرتبة من الأكثر استعجالاً.",
        "no_items": "لا توجد بنود تطابق هذه الخيارات.",
        "m_assessed": "تم تقييمها", "m_gaps": "الفجوات (غير المستوفاة)", "m_pending": "لم يُسأل بعد",
        "assessed": "تم تقييمها", "completed": "مكتملة", "gaps": "فجوات",
        "overview_note": "المكتمل = مستوفى أو لا ينطبق. البنود «مستوفى جزئياً» و«غير مستوفى» تُعد فجوات وتظهر في تبويب قائمة الفجوات.",
        "escalation": "شرط التصعيد", "basis": "أساس التقييم",
        "source_links": "روابط المصدر", "source_clause": "المصدر وملخص الضابط",
        "status_tip": "حدد الحالة بعد الاتفاق مع العميل. البنود «مستوفى جزئياً» و«غير مستوفى» تظهر في قائمة الفجوات.",
        "basis_tip": "الافتراض الذي بُني عليه تقييم الخطورة، وهو وجود قصور بسيط. الحالات الأسوأ تُعالج عبر شرط التصعيد.",
        "escalation_tip": "إذا تحقق هذا الشرط، ابدأ التحقيق والاحتواء فوراً حسب الحاجة وسجل الأولوية المصعّدة.",
    },
}

VALUE_AR = {
    "Not yet asked": "لم يُسأل بعد", "Satisfied": "مستوفى",
    "Partially satisfied": "مستوفى جزئياً", "Not satisfied": "غير مستوفى", "N/A": "لا ينطبق",
    "High": "عالية", "Medium": "متوسطة", "Low": "منخفضة",
    "Immediate": "فوري", "1-2 Weeks": "من أسبوع إلى أسبوعين",
    "1 Month": "خلال شهر", "1-3 Months": "من شهر إلى 3 أشهر", "3-6 Months": "من 3 إلى 6 أشهر",
}


def show(value, lang):
    """Translate a stored value (status / risk / urgency) for display."""
    return VALUE_AR.get(value, value) if lang == "ar" else value


# ----------------------------------------------------------------------
# 3. DATA LOGIC (no screen code here, so it is easy to test)
# ----------------------------------------------------------------------
def load_data(path=CSV_PATH):
    """Read the CSV. 'utf-8-sig' also handles files saved by Excel (Arabic stays intact)."""
    df = pd.read_csv(path, encoding="utf-8-sig", dtype=str).fillna("")
    df.columns = [c.strip() for c in df.columns]
    for col in df.columns:
        df[col] = df[col].str.strip()
    if "item_id" in df.columns:
        df = df[df["item_id"] != ""].reset_index(drop=True)
    return df


def missing_columns(df):
    return [c for c in REQUIRED_COLUMNS if c not in df.columns]


def check_values(df):
    """Return a list of human-readable problems in the CSV (empty list = all good)."""
    problems = []
    dups = df.loc[df["item_id"].duplicated(), "item_id"].tolist()
    if dups:
        problems.append("Duplicate item_id: " + ", ".join(dups))
    bad_risk = df.loc[~df["risk"].isin(RISK_ORDER), "item_id"].tolist()
    if bad_risk:
        problems.append("Unknown risk value (use High / Medium / Low) in: " + ", ".join(bad_risk))
    bad_urg = df.loc[~df["urgency"].isin(URGENCY_ORDER), "item_id"].tolist()
    if bad_urg:
        problems.append("Unknown urgency value (use " + " / ".join(URGENCY_ORDER) + ") in: " + ", ".join(bad_urg))
    for col in ["section", "standard_control", "audit_question", "action_items", "justification"]:
        empty = df.loc[df[col] == "", "item_id"].tolist()
        if empty:
            problems.append(f"Empty '{col}' in: " + ", ".join(empty))
    for col in ["rating_basis", "escalation_trigger", "reference_link", "clause_excerpt"]:
        if col in df.columns:
            empty = df.loc[df[col] == "", "item_id"].tolist()
            if empty:
                problems.append(f"Empty '{col}' in: " + ", ".join(empty))
    return problems


def get_text(row, col, lang):
    """Arabic text if the language is Arabic and the *_ar cell is filled, else English."""
    if lang == "ar":
        arabic = row.get(col + "_ar", "")
        if isinstance(arabic, str) and arabic.strip():
            return arabic
    value = row.get(col, "")
    return value if isinstance(value, str) else ""


def localize(df, lang):
    out = df.copy()
    if lang == "ar":
        for col in ["section", "audit_question", "action_items", "justification"]:
            ar_col = col + "_ar"
            if ar_col in out.columns:
                out[col] = [a if a else e for a, e in zip(out[ar_col], out[col])]
    return out


def tip_label(label, tip):
    """Bold label that shows a tooltip when the mouse hovers over it."""
    return (f'<b title="{html.escape(tip)}" style="cursor:help; border-bottom:1px dotted gray;">'
            f"{html.escape(label)}</b>")


def bullets(text):
    """Turn 'a | b | c' into a markdown bullet list."""
    parts = [p.strip() for p in text.split("|") if p.strip()]
    return "\n".join(f"- {p}" for p in parts)


def status_counts(df, statuses):
    """Count items by state: total, not yet asked, completed (Satisfied / N/A), gaps."""
    states = [statuses.get(i, STATUSES[0]) for i in df["item_id"]]
    return {
        "total": len(states),
        "pending": sum(x == STATUSES[0] for x in states),
        "done": sum(x in DONE_STATUSES for x in states),
        "gaps": sum(x in GAP_STATUSES for x in states),
    }


def progress_by_section(df, statuses):
    return [(section, status_counts(df[df["section"] == section], statuses))
            for section in df["section"].unique()]


def build_gap_list(df, statuses):
    """Items marked Partially/Not satisfied, sorted most urgent first."""
    out = df.copy()
    out["status"] = out["item_id"].map(lambda i: statuses.get(i, STATUSES[0]))
    out = out[out["status"].isin(GAP_STATUSES)].copy()
    out["_risk"] = out["risk"].map(RISK_ORDER).fillna(99)
    out["_urgency"] = out["urgency"].map(URGENCY_ORDER).fillna(99)
    out = out.sort_values(SORT_ORDER).drop(columns=["_risk", "_urgency"])
    out.insert(0, "rank", range(1, len(out) + 1))
    return out.reset_index(drop=True)


def load_statuses():
    if os.path.exists(STATUS_PATH):
        try:
            with open(STATUS_PATH, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_statuses(statuses):
    try:
        with open(STATUS_PATH, "w", encoding="utf-8") as f:
            json.dump(statuses, f, ensure_ascii=False)
    except Exception:
        pass  # never crash the app just because saving failed


# ----------------------------------------------------------------------
# 4. SCREEN CODE
# ----------------------------------------------------------------------
def on_status_change(item_id):
    """Runs the moment someone changes a status dropdown."""
    st.session_state.statuses[item_id] = st.session_state[f"sel_{item_id}"]
    save_statuses(st.session_state.statuses)


def render_item(row, lang, T):
    item_id = row["item_id"]
    key = f"sel_{item_id}"
    # first time this item is drawn: start from the saved status
    st.session_state.setdefault(key, st.session_state.statuses.get(item_id, STATUSES[0]))

    with st.container(border=True):
        title = row.get("title", "")
        st.markdown(f"### {item_id}" + (f" · {title}" if title else ""))
        st.caption(get_text(row, "section", lang))
        st.markdown(f"**{T['question']}**  \n{get_text(row, 'audit_question', lang)}")

        c1, c2, c3 = st.columns(3)
        c1.markdown(f"**{T['risk']}:** {show(row['risk'], lang)}")
        c2.markdown(f"**{T['urgency']}:** {show(row['urgency'], lang)}")
        c3.markdown(f"**{T['standard']}:** {row['standard_control']}")

        st.markdown(f"**{T['actions']}**")
        st.markdown(bullets(get_text(row, "action_items", lang)))
        st.markdown(f"**{T['why']}**  \n{get_text(row, 'justification', lang)}")
        if row.get("rating_basis", ""):
            st.markdown(f"{tip_label(T['basis'], T['basis_tip'])}: {html.escape(row['rating_basis'])}",
                        unsafe_allow_html=True)
        if row.get("escalation_trigger", ""):
            st.markdown(f"{tip_label(T['escalation'], T['escalation_tip'])}: {html.escape(row['escalation_trigger'])}",
                        unsafe_allow_html=True)

        if row.get("evidence_to_request", ""):
            st.markdown(f"**{T['evidence']}:** {row['evidence_to_request']}")
        if row.get("owner", ""):
            st.markdown(f"**{T['owner']}:** {row['owner']}")

        # BONUS: pop-up with the exact text of the standard + a link
        excerpt = row.get("clause_excerpt", "")
        link = row.get("reference_link", "")
        if excerpt or link:
            with st.popover(T["source_clause"] if excerpt else T["source_links"]):
                if excerpt:
                    st.markdown(excerpt)
                links = [x.strip() for x in link.split("|") if x.strip()]
                for i, url in enumerate(links, 1):
                    label = T["open_link"] if len(links) == 1 else f"{T['open_link']} ({i})"
                    st.markdown(f"[{label}]({url})")

        st.selectbox(
            T["status"], STATUSES, key=key,
            format_func=lambda s: show(s, lang),
            on_change=on_status_change, args=(item_id,), help=T["status_tip"],
        )


def main():
    st.set_page_config(page_title="Cybersecurity Audit Checklist", layout="wide")

    if "statuses" not in st.session_state:
        st.session_state.statuses = load_statuses()

    if not os.path.exists(CSV_PATH):
        st.error(f"Cannot find {CSV_PATH}. Put it in the same folder as app.py.")
        st.stop()

    df = load_data()
    missing = missing_columns(df)
    if missing:
        st.error("checklist.csv is missing these columns: " + ", ".join(missing))
        st.stop()

    # --- sidebar: language, filters ---
    choice = st.sidebar.radio("Language / اللغة", ["English", "العربية"])
    lang = "ar" if choice == "العربية" else "en"
    T = TEXT[lang]
    if lang == "ar":  # right-to-left layout for Arabic
        st.markdown(
            "<style>.block-container{direction:rtl;text-align:right;}</style>",
            unsafe_allow_html=True,
        )

    labels = {
        s: get_text(df[df["section"] == s].iloc[0], "section", lang)
        for s in df["section"].unique()
    }
    section_choice = st.sidebar.selectbox(
        T["section_filter"], ["__all__"] + list(labels),
        format_func=lambda s: T["all"] if s == "__all__" else labels[s],
    )
    hide_done = st.sidebar.checkbox(T["hide_done"])  # BONUS: hide completed items

    with st.sidebar.expander("⚠"):
        if st.button(T["reset"]):
            st.session_state.statuses = {}
            save_statuses({})
            for k in [k for k in st.session_state if k.startswith("sel_")]:
                del st.session_state[k]
            st.rerun()

    statuses = st.session_state.statuses

    st.title(T["title"])
    problems = check_values(df)
    if problems:
        st.warning("Fix these in checklist.csv:\n\n" + "\n".join(f"- {p}" for p in problems))

    tab_overview, tab_checklist, tab_gaps = st.tabs(
        [T["tab_overview"], T["tab_checklist"], T["tab_gaps"]]
    )

    # --- tab 1: overview ---
    with tab_overview:
        with st.expander("NOOJ client profile / ملف العميل"):
            st.write(CLIENT_PROFILE)
        st.info("Immediate = begin corrective action without delay. Other urgency labels are baseline remediation targets; serious findings trigger immediate investigation and containment. These are audit-team priorities, not universal standards deadlines. The gap list sorts baseline urgency; escalation triggers require auditor judgment.")
        total = status_counts(df, statuses)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric(T["m_assessed"], f"{total['total'] - total['pending']} / {total['total']}")
        m2.metric(T["done_count"], f"{total['done']} / {total['total']}")
        m3.metric(T["m_gaps"], total["gaps"])
        m4.metric(T["m_pending"], total["pending"])
        st.caption(T["overview_note"])
        for section, c in progress_by_section(df, statuses):
            assessed = c["total"] - c["pending"]
            st.markdown(
                f"**{labels[section]}** — {T['assessed']} {assessed}/{c['total']} · "
                f"{T['completed']} {c['done']} · {T['gaps']} {c['gaps']}"
            )
            st.progress(assessed / c["total"] if c["total"] else 0.0)

    # --- tab 2: checklist ---
    with tab_checklist:
        view = df
        if section_choice != "__all__":
            view = view[view["section"] == section_choice]
        if hide_done:
            view = view[~view["item_id"].map(
                lambda i: statuses.get(i, STATUSES[0]) in DONE_STATUSES)]
        if view.empty:
            st.info(T["no_items"])
        for _, row in view.iterrows():
            render_item(row, lang, T)

    # --- tab 3: gap list (your final deliverable) ---
    with tab_gaps:
        gaps = build_gap_list(df, statuses)
        if gaps.empty:
            st.info(T["no_gaps"])
        else:
            st.caption(T["gap_intro"])
            display = localize(gaps, lang)
            display["status"] = display["status"].map(lambda s: show(s, lang))
            display["risk"] = display["risk"].map(lambda s: show(s, lang))
            display["urgency"] = display["urgency"].map(lambda s: show(s, lang))
            wanted = ["rank", "item_id", "title", "section", "audit_question", "action_items",
                      "risk", "urgency", "escalation_trigger", "owner", "status"]
            display = display[[c for c in wanted if c in display.columns]]
            st.dataframe(display, hide_index=True)
            st.download_button(
                T["download"], display.to_csv(index=False).encode("utf-8-sig"),
                file_name="gap_list.csv", mime="text/csv",
            )


if __name__ == "__main__":
    main()
