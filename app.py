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
import hashlib
from pathlib import Path

import pandas as pd
import streamlit as st

# ----------------------------------------------------------------------
# 1. SETTINGS - change these only if your team uses different wording
# ----------------------------------------------------------------------
CLIENT_PROFILE = 'For this academic audit, NOOJ is assumed to be an Egypt-based retail business with an e-commerce website and physical stores serving primarily Egypt. Customers create accounts, browse products, place orders and pay by card online or at store terminals. A merchant-managed online payment page is assumed to send card details directly to a PCI DSS-compliant payment service provider; NOOJ retains order records and transaction references rather than full card numbers or card security codes. The website and supporting systems are assumed to use cloud hosting, managed databases, backups and third-party services. The audit covers customer data, payment security, identity, network security, providers and continuity during peak sales. A mobile app is outside the assumed scope unless confirmed. Confirm the payment integration, data flows, provider responsibility matrix, and applicable PCI DSS requirements with the client and acquirer; outsourcing does not automatically eliminate PCI obligations. These are working assumptions for the academic exercise, not verified facts about a real company.'

CSV_PATH = Path(__file__).resolve().with_name("checklist.csv")
# Assessments are isolated in session state, never written to a shared server file.

# Statuses are stored in English; Arabic is used for the display and gap export.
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
    "title", "rating_basis", "escalation_trigger", "reference_link", "member",
    "owner", "evidence_to_request", "clause_excerpt",
    "title_ar", "section_ar", "standard_control_ar", "audit_question_ar",
    "action_items_ar", "justification_ar", "rating_basis_ar", "escalation_trigger_ar",
    "owner_ar", "evidence_to_request_ar", "clause_excerpt_ar",
]
# Reference links can contain multiple URLs separated by " | ".
# All bilingual checklist fields are required in this version.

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

TEXT["en"].update({'profile': 'NOOJ client profile', 'urgency_note': 'Immediate means start corrective action without delay. Other labels are baseline remediation targets. If an escalation condition is observed, mark it on the item to move that gap to Immediate. These are audit-team priorities, not universal standards deadlines. Confirm applicability and evidence before assigning status.', 'backup_panel': 'Assessment backup and reset', 'session_note': 'Assessments are private to this browser session. Reloading or reconnecting can lose them. Download a backup before leaving; restore it here. Backups from different checklist versions are rejected.', 'backup_download': 'Download assessment backup (JSON)', 'backup_upload': 'Choose assessment backup (JSON)', 'restore': 'Restore assessment (replace current statuses)', 'restore_ok': 'Assessment restored.', 'restore_error': 'Backup is invalid or belongs to another checklist version. Current assessment was not changed.', 'confirm_reset': 'Confirm reset of this session only', 'missing_file': 'Cannot find checklist.csv in the app folder.', 'missing_columns': 'Missing required CSV columns: ', 'warning': 'Correct these checklist.csv problems:', 'duplicate': 'Duplicate item ID: ', 'bad_risk': 'Invalid risk value in: ', 'bad_urgency': 'Invalid urgency value in: ', 'empty_field': 'Empty field {field} in: ', 'trigger_observed': 'Escalation condition observed — prioritize immediately', 'trigger_help': 'Use only after confirming evidence of the listed condition. The baseline urgency stays unchanged. The gap is sorted by effective urgency.', 'gap_intro': 'Unresolved items, sorted by effective urgency and risk. Confirmed escalation conditions move a gap to Immediate.', 'basis_tip': 'The assumed deficiency used to assign baseline risk and urgency. More severe findings are handled by the escalation trigger.', 'escalation_tip': 'When evidence confirms the condition, act without delay as appropriate and mark the escalation checkbox for this gap.'})
TEXT["ar"].update({'profile': 'ملف العميل NOOJ', 'urgency_note': 'فوري يعني بدء الإجراء التصحيحي دون تأخير. المهل الأخرى أهداف أساسية للمعالجة. عند تحقق شرط التصعيد، حدده في البند لنقل الفجوة إلى الأولوية الفورية. هذه أولويات فريق التدقيق وليست مهلاً عامة تفرضها المعايير. تحقق من الانطباق والأدلة قبل تحديد الحالة.', 'backup_panel': 'نسخ التقييم احتياطياً وإعادة التعيين', 'session_note': 'التقييم معزول داخل جلسة المتصفح الحالية. قد تفقده عند تحديث الصفحة أو إعادة الاتصال. حمّل نسخة احتياطية قبل المغادرة واستعدها هنا. لا تقبل نسخ إصدارات أخرى من القائمة.', 'backup_download': 'تحميل نسخة احتياطية للتقييم (JSON)', 'backup_upload': 'اختر النسخة الاحتياطية للتقييم (JSON)', 'restore': 'استعادة التقييم (استبدال الحالات الحالية)', 'restore_ok': 'تمت استعادة التقييم.', 'restore_error': 'النسخة الاحتياطية غير صالحة أو تخص إصداراً آخر من القائمة. لم يتغير التقييم الحالي.', 'confirm_reset': 'تأكيد إعادة تعيين هذه الجلسة فقط', 'missing_file': 'لم يُعثر على checklist.csv في مجلد التطبيق.', 'missing_columns': 'أعمدة مطلوبة مفقودة من القائمة: ', 'warning': 'صحح المشكلات التالية في ملف القائمة:', 'duplicate': 'معرف بند مكرر: ', 'bad_risk': 'قيمة خطورة غير صالحة في: ', 'bad_urgency': 'قيمة استعجال غير صالحة في: ', 'empty_field': 'الحقل {field} فارغ في: ', 'trigger_observed': 'تحقق شرط التصعيد — أولوية فورية', 'trigger_help': 'حدد هذا الخيار فقط بعد إثبات الشرط المذكور. تبقى الأولوية الأساسية كما هي وتُرتب الفجوة وفق الأولوية الفعلية.', 'gap_intro': 'الفجوات غير المستوفاة مرتبة حسب الاستعجال الفعلي والخطورة. يؤدي تحقق شرط التصعيد إلى أولوية فورية.', 'basis_tip': 'القصور المفترض الذي بُني عليه تقييم الخطورة والاستعجال الأساسي. الحالات الأشد تعالج وفق شرط التصعيد.', 'escalation_tip': 'عند إثبات الشرط، اتخذ إجراء دون تأخير حسب الحالة وحدد خيار التصعيد لهذه الفجوة.'})
CLIENT_PROFILE_AR = 'لأغراض هذا التدقيق الأكاديمي، يُفترض أن NOOJ شركة بيع بالتجزئة مقرها مصر، تدير موقعاً للتجارة الإلكترونية ومتاجر فعلية وتخدم السوق المصري أساساً. ينشئ العملاء حسابات ويتصفحون المنتجات ويقدمون الطلبات ويدفعون بالبطاقة عبر الإنترنت أو أجهزة الدفع في المتاجر. يُفترض أن صفحة الدفع التي يديرها التاجر ترسل بيانات البطاقة مباشرة إلى مزود خدمات دفع ملتزم بمعيار PCI DSS؛ وتحتفظ NOOJ بسجلات الطلبات ومراجع المعاملات بدلاً من أرقام البطاقات الكاملة أو رموز الأمان. يُفترض استخدام الاستضافة السحابية وقواعد البيانات المدارة والنسخ الاحتياطية وخدمات الأطراف الثالثة. يشمل التدقيق بيانات العملاء وأمن الدفع والهوية والشبكات والمزودين واستمرارية الخدمة في ذروة المبيعات. التطبيق المحمول خارج النطاق المفترض ما لم يؤكد وجوده. أكد مع العميل والجهة المستحوذة على المدفوعات تكامل الدفع وتدفقات البيانات ومصفوفة مسؤوليات المزود ومتطلبات PCI DSS المنطبقة؛ الاستعانة بمزود خارجي لا تلغي الالتزامات تلقائياً. هذه افتراضات لأغراض أكاديمية وليست حقائق مثبتة عن شركة حقيقية.'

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


def check_values(df, lang="en"):
    """Return a list of human-readable problems in the CSV (empty list = all good)."""
    problems = []
    T = TEXT[lang]
    dups = df.loc[df["item_id"].duplicated(), "item_id"].tolist()
    if dups:
        problems.append(T["duplicate"] + ", ".join(dups))
    bad_risk = df.loc[~df["risk"].isin(RISK_ORDER), "item_id"].tolist()
    if bad_risk:
        problems.append(T["bad_risk"] + ", ".join(bad_risk))
    bad_urg = df.loc[~df["urgency"].isin(URGENCY_ORDER), "item_id"].tolist()
    if bad_urg:
        problems.append(T["bad_urgency"] + ", ".join(bad_urg))
    for col in REQUIRED_COLUMNS:
        empty = df.loc[df[col] == "", "item_id"].tolist()
        if empty:
            problems.append(T["empty_field"].format(field=col) + ", ".join(empty))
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
        for col in LOCALIZED_FIELDS:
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


def build_gap_list(df, statuses, escalated=None):
    """Items marked Partially/Not satisfied, sorted by effective urgency then risk."""
    out = df.copy()
    out["status"] = out["item_id"].map(lambda i: statuses.get(i, STATUSES[0]))
    out = out[out["status"].isin(GAP_STATUSES)].copy()
    out["_risk"] = out["risk"].map(RISK_ORDER).fillna(99)
    escalated = set(escalated or [])
    out["effective_urgency"] = ["Immediate" if i in escalated else u for i, u in zip(out["item_id"], out["urgency"])]
    out["_urgency"] = out["effective_urgency"].map(URGENCY_ORDER).fillna(99)
    out = out.sort_values(SORT_ORDER).drop(columns=["_risk", "_urgency"])
    out.insert(0, "rank", range(1, len(out) + 1))
    return out.reset_index(drop=True)


LOCALIZED_FIELDS = [
    "title", "section", "standard_control", "audit_question", "action_items",
    "justification", "rating_basis", "escalation_trigger", "owner",
    "evidence_to_request", "clause_excerpt",
]

GAP_COLUMNS = [
    "rank", "item_id", "title", "section", "status", "risk", "urgency",
    "effective_urgency", "owner", "standard_control", "audit_question",
    "justification", "rating_basis", "action_items", "escalation_trigger",
    "evidence_to_request", "clause_excerpt", "reference_link",
]
GAP_HEADERS = {
    "en": dict(zip(GAP_COLUMNS, [
        "Rank", "Item ID", "Title", "Domain", "Status", "Risk", "Baseline urgency",
        "Effective urgency", "Responsible owner", "Standard and control", "Audit question",
        "Justification", "Rating basis", "Action items", "Escalation trigger",
        "Evidence to request", "Control summary", "Reference links",
    ])),
    "ar": dict(zip(GAP_COLUMNS, [
        "الترتيب", "معرف البند", "العنوان", "المجال", "الحالة", "الخطورة", "الاستعجال الأساسي",
        "الاستعجال الفعلي", "الجهة المسؤولة", "المعيار والضابط", "سؤال التدقيق",
        "المبرر", "أساس التقييم", "الإجراءات المطلوبة", "شرط التصعيد",
        "الأدلة المطلوبة", "ملخص الضابط", "روابط المصادر",
    ])),
}


def checklist_fingerprint(df):
    return hashlib.sha256(df.to_csv(index=False).encode("utf-8")).hexdigest()


def backup_bytes(df, statuses, escalated):
    ids = set(df["item_id"])
    clean = {i: s for i, s in statuses.items() if i in ids and s in STATUSES}
    escalations = sorted(i for i in escalated if i in ids and clean.get(i) in GAP_STATUSES)
    return json.dumps({"version": 1, "checklist": checklist_fingerprint(df),
                       "statuses": clean, "escalated": escalations},
                      ensure_ascii=False, indent=2).encode("utf-8")


def parse_backup(raw, df):
    if len(raw) > 1000000:
        raise ValueError("backup size")
    data = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(data, dict) or data.get("version") != 1 or data.get("checklist") != checklist_fingerprint(df):
        raise ValueError("backup version or checklist")
    statuses = data.get("statuses")
    escalated = data.get("escalated", [])
    ids = set(df["item_id"])
    if not isinstance(statuses, dict) or any(i not in ids or not isinstance(s, str) or s not in STATUSES for i, s in statuses.items()):
        raise ValueError("invalid statuses")
    if not isinstance(escalated, list) or any(not isinstance(i, str) or i not in ids or statuses.get(i) not in GAP_STATUSES for i in escalated):
        raise ValueError("invalid escalations")
    return statuses, set(escalated)


def gap_display(gaps, lang):
    display = localize(gaps, lang)
    for col in ["status", "risk", "urgency", "effective_urgency"]:
        display[col] = display[col].map(lambda s: show(s, lang))
    return display[GAP_COLUMNS].rename(columns=GAP_HEADERS[lang])


def replace_assessment(statuses, escalated):
    st.session_state.statuses = dict(statuses)
    st.session_state.escalated = set(escalated)
    # Clear widget mirrors before rendering to avoid stale statuses.
    for k in list(st.session_state):
        if k.startswith(("sel_", "esc_")):
            del st.session_state[k]


# ----------------------------------------------------------------------
# 4. SCREEN CODE
# ----------------------------------------------------------------------
def on_status_change(item_id):
    """Runs the moment someone changes a status dropdown."""
    st.session_state.statuses[item_id] = st.session_state[f"sel_{item_id}"]
    if st.session_state.statuses[item_id] not in GAP_STATUSES:
        st.session_state.escalated.discard(item_id)
        st.session_state.pop(f"esc_{item_id}", None)


def on_escalation_change(item_id):
    if st.session_state[f"esc_{item_id}"]:
        st.session_state.escalated.add(item_id)
    else:
        st.session_state.escalated.discard(item_id)


def render_item(row, lang, T):
    item_id = row["item_id"]
    key = f"sel_{item_id}"
    # first time this item is drawn: start from the saved status
    st.session_state[key] = st.session_state.statuses.get(item_id, STATUSES[0])

    with st.container(border=True):
        title = get_text(row, "title", lang)
        st.markdown(f"### {item_id}" + (f" · {title}" if title else ""))
        st.caption(get_text(row, "section", lang))
        st.markdown(f"**{T['question']}**  \n{get_text(row, 'audit_question', lang)}")

        c1, c2, c3 = st.columns(3)
        c1.markdown(f"**{T['risk']}:** {show(row['risk'], lang)}")
        c2.markdown(f"**{T['urgency']}:** {show(row['urgency'], lang)}")
        c3.markdown(f"**{T['standard']}:** {get_text(row, 'standard_control', lang)}")

        st.markdown(f"**{T['actions']}**")
        st.markdown(bullets(get_text(row, "action_items", lang)))
        st.markdown(f"**{T['why']}**  \n{get_text(row, 'justification', lang)}")
        if row.get("rating_basis", ""):
            st.markdown(f"{tip_label(T['basis'], T['basis_tip'])}: {html.escape(get_text(row, 'rating_basis', lang))}",
                        unsafe_allow_html=True)
        if row.get("escalation_trigger", ""):
            st.markdown(f"{tip_label(T['escalation'], T['escalation_tip'])}: {html.escape(get_text(row, 'escalation_trigger', lang))}",
                        unsafe_allow_html=True)

        if row.get("evidence_to_request", ""):
            st.markdown(f"**{T['evidence']}:** {get_text(row, 'evidence_to_request', lang)}")
        if row.get("owner", ""):
            st.markdown(f"**{T['owner']}:** {get_text(row, 'owner', lang)}")

        # Source pop-up: clearly labeled paraphrase and original source links.
        excerpt = get_text(row, "clause_excerpt", lang)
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
        if st.session_state.statuses.get(item_id, STATUSES[0]) in GAP_STATUSES:
            esc_key = f"esc_{item_id}"
            st.session_state[esc_key] = item_id in st.session_state.escalated
            st.checkbox(T["trigger_observed"], key=esc_key, on_change=on_escalation_change,
                        args=(item_id,), help=T["trigger_help"])



def main():
    st.set_page_config(page_title="Cybersecurity Audit Checklist", layout="wide")

    # Select language before validation so warnings are translated as well.
    choice = st.sidebar.radio("Language / اللغة", ["English", "العربية"], key="language")
    lang = "ar" if choice == "العربية" else "en"
    T = TEXT[lang]
    if lang == "ar":
        st.markdown(
            "<style>.block-container,[data-testid='stSidebar']{direction:rtl;text-align:right;}"
            "[data-testid='stMarkdownContainer']{text-align:start;}</style>",
            unsafe_allow_html=True,
        )

    if not CSV_PATH.exists():
        st.error(T["missing_file"])
        st.stop()
    df = load_data()
    missing = missing_columns(df)
    if missing:
        st.error(T["missing_columns"] + ", ".join(missing))
        st.stop()
    problems = check_values(df, lang)
    if problems:
        st.warning(T["warning"] + "\n\n" + "\n".join(f"- {x}" for x in problems))
        st.stop()
    fingerprint = checklist_fingerprint(df)
    if st.session_state.get("checklist_fingerprint") != fingerprint:
        replace_assessment({}, set())
        st.session_state.checklist_fingerprint = fingerprint

    labels = {
        s: get_text(df[df["section"] == s].iloc[0], "section", lang)
        for s in df["section"].unique()
    }
    section_choice = st.sidebar.selectbox(
        T["section_filter"], ["__all__"] + list(labels),
        format_func=lambda s: T["all"] if s == "__all__" else labels[s], key="domain_filter",
    )
    hide_done = st.sidebar.checkbox(T["hide_done"], key="hide_completed")  # BONUS: hide completed items

    with st.sidebar.expander(T["backup_panel"]):
        st.caption(T["session_note"])
        st.download_button(
            T["backup_download"], backup_bytes(df, st.session_state.statuses, st.session_state.escalated),
            file_name="nooj_assessment_backup.json", mime="application/json", key="backup_download",
        )
        uploaded = st.file_uploader(T["backup_upload"], type=["json"], key="backup_file")
        if uploaded is not None and st.button(T["restore"], key="restore_backup"):
            try:
                restored, escalated = parse_backup(uploaded.getvalue(), df)
            except (ValueError, TypeError, UnicodeError):
                st.error(T["restore_error"])
            else:
                replace_assessment(restored, escalated)
                st.session_state.restored_notice = True
                st.rerun()
        if st.session_state.pop("restored_notice", False):
            st.success(T["restore_ok"])
        confirmed = st.checkbox(T["confirm_reset"], key="reset_confirm")
        if st.button(T["reset"], key="reset_session", disabled=not confirmed):
            replace_assessment({}, set())
            st.rerun()

    statuses = st.session_state.statuses
    st.title(T["title"])

    tab_overview, tab_checklist, tab_gaps = st.tabs(
        [T["tab_overview"], T["tab_checklist"], T["tab_gaps"]]
    )

    # --- tab 1: overview ---
    with tab_overview:
        with st.expander(T["profile"]):
            st.write(CLIENT_PROFILE_AR if lang == "ar" else CLIENT_PROFILE)
        st.info(T["urgency_note"])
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
        gaps = build_gap_list(df, statuses, st.session_state.escalated)
        if gaps.empty:
            st.info(T["no_gaps"])
        else:
            st.caption(T["gap_intro"])
            display = gap_display(gaps, lang)
            st.dataframe(display, hide_index=True)
            st.download_button(
                T["download"], display.to_csv(index=False).encode("utf-8-sig"),
                file_name="gap_list.csv", mime="text/csv",
            )


if __name__ == "__main__":
    main()
