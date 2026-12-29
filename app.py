"""RepoPilot Streamlit entry point."""
import os
import secrets
from agent import analyze, models
from github_client import parse_repo
from memory_store import memory
from tools import collect


def main():
    import streamlit as st
    st.set_page_config(page_title="RepoPilot AI", page_icon="🛰️", layout="wide")
    scheme = st.get_option("theme.base")
    if scheme not in ("light", "dark"):
        scheme = "light dark"
    st.markdown("""<style>
    .stApp {color-scheme:SCHEME}
    .stApp [data-testid="stExpander"] summary,.stApp [data-baseweb="select"] div{color:var(--ink)}
    .stApp [data-testid="stMarkdownContainer"] a{color:var(--accent)}
    .stApp {
      --paper:light-dark(#f3f6fb,#0c1422); --panel:light-dark(#ffffff,#172438);
      --ink:light-dark(#14243b,#f1f6ff); --muted:light-dark(#445670,#c1d0e5);
      --edge:light-dark(#74849b,#8298b6); --line:light-dark(#d3deed,#394e69);
      --accent:light-dark(#154ca3,#95c5ff);
      background:var(--paper);color:var(--ink)
    }
    .block-container{max-width:1150px;padding-top:4.3rem}
    [data-testid="stSidebar"],[data-testid="stBottom"]>div{background:var(--panel)}
    [data-testid="stSidebar"]{border-right:1px solid var(--line)}
    .stApp :is(h1,h2,h3,h4,label,[data-testid="stText"],[data-testid="stMetricValue"]){
      color:var(--ink);font-family:Inter,"Segoe UI",system-ui,sans-serif}
    [data-testid="stText"],[data-testid="stText"] pre{
      font:400 1.04rem/1.65 "Segoe UI",system-ui,sans-serif!important;overflow-wrap:anywhere}
    .stApp [data-testid="stCaptionContainer"] p{color:var(--muted);font-size:.94rem;line-height:1.55}
    .stApp label p{font-size:1rem;font-weight:600;color:var(--ink)}
    .hero{display:flex;align-items:center;gap:22px;background:linear-gradient(110deg,#071b36,#123968);
      color:#fff;border-radius:18px;padding:28px 32px;border:1px solid #42608a}
    .hero strong{display:block;font:750 clamp(1.8rem,4vw,2.45rem)/1.3 system-ui;letter-spacing:-.04em}
    .hero small{color:#86f5cf;font:700 .77rem system-ui;letter-spacing:.15em}
    .hero svg{flex:none;color:#86f5cf}
    [data-testid="stForm"],[data-testid="stMetric"],[data-testid="stChatMessage"],[data-testid="stExpander"] details{
      background:var(--panel);border:1px solid var(--line);border-radius:14px;
      box-shadow:0 3px 10px #061f4008}
    [data-testid="stForm"]{padding:20px}
    [data-testid="stMetric"]{padding:16px;border-top:4px solid var(--accent)}
    .stApp [data-testid="stMetricValue"]{font-weight:700;color:var(--accent)}
    .stApp :is([data-baseweb="base-input"],[data-baseweb="input"],[data-baseweb="select"]>div,
      [data-testid="stChatInput"],input,textarea){
      background:var(--panel)!important;color:var(--ink)!important;caret-color:var(--ink)}
    .stApp :is([data-baseweb="input"],[data-baseweb="select"]>div,[data-testid="stChatInput"]){
      border:1px solid var(--edge)!important;border-radius:10px}
    .stApp :is(input,textarea)::placeholder{color:var(--muted)!important;opacity:1}
    .stApp :is([data-testid="stButton"],[data-testid="stFormSubmitButton"]) button{
      background:#153760!important;color:white!important;border:1px solid #628bbc;
      border-radius:10px;min-height:44px;font-weight:650}
    .stApp [data-testid="stFormSubmitButton"] button{background:#076441!important;border-color:#399b79}
    .stApp :is([data-testid="stButton"],[data-testid="stFormSubmitButton"]) button p{
      color:white!important;font-weight:650;font-size:1rem}
    .stApp :is([data-testid="stButton"],[data-testid="stFormSubmitButton"]) button:hover{
      background:#104eaa!important}
    .stApp :is(button:focus-visible,[data-baseweb="input"]:focus-within,[data-testid="stChatInput"]:focus-within){
      outline:3px solid var(--accent);outline-offset:3px}
    .stApp [data-testid="stProgress"] [role="progressbar"]>div>div{background:var(--accent)}
    @media(max-width:700px){.hero{padding:19px}.hero svg{display:none}
      .block-container{padding-inline:1rem}[data-testid="stForm"]{padding:14px}}
    </style>""".replace("SCHEME", scheme), unsafe_allow_html=True)
    s = st.session_state
    for field, default in dict(chat=[], log=[], recent=[], choices=[], data=None,
                               style="Concise", report="", token="", repo="").items():
        s.setdefault(field, default)
    uri = os.getenv("MONGODB_URI")
    if not uri:
        try:
            uri = st.secrets.get("MONGODB_URI")
        except (FileNotFoundError, KeyError):
            pass

    def save():
        if uri and s.token:
            try:
                memory(uri, s.token, dict(style=s.style, recent=s.recent))
                return True
            except Exception:
                st.warning("Atlas unavailable. Changes remain in this session.")
        return False

    def invalidate():
        s.choices = []

    with st.sidebar:
        st.subheader("Agent settings")
        key = st.text_input("Gemini API key", type="password", on_change=invalidate,
                            help="Use only a deployment you trust. Sent to Google for validation and AI calls.").strip()
        if st.button("Validate key", disabled=not key, use_container_width=True):
            invalidate()
            try:
                s.choices = models(key)
            except Exception:
                st.error("Cannot list Gemini Flash models. Check key, access and quota.")
        if s.choices:
            st.success("Models accessible · " + s.choices[0])
        else:
            st.caption("GitHub tools work without AI.")
        st.divider()
        st.subheader("Memory")
        if uri:
            if not s.token:
                token = st.text_input("Existing memory token", type="password")
                if st.button("Restore profile"):
                    try:
                        record = memory(uri, token.strip())
                        if record:
                            s.style = record["style"]
                            s.recent = record["recent"]
                            s.token = token.strip()
                            st.rerun()
                        else:
                            st.warning("Profile not found.")
                    except Exception:
                        st.warning("Check token or Atlas connection.")
                if st.button("Create private profile"):
                    s.token = secrets.token_hex(32)
                    if save():
                        st.rerun()
                    s.token = ""
            else:
                st.text_input("Save this private recovery token", value=s.token,
                              type="password", key="recovery")
                if st.button("Disconnect profile"):
                    s.token, s.recent, s.style = "", [], "Concise"
                    st.rerun()
        st.caption("Atlas connected" if s.token else "Session only")
        st.selectbox("Explanation style", ["Concise", "Beginner", "Technical"], key="style")
        if s.token and st.button("Save preferences"):
            if save():
                st.success("Saved")
        if s.recent:
            st.markdown("**Recently analyzed**")
            for item in s.recent:
                if st.button(item, key="recent_" + item):
                    s.url = "https://github.com/" + item

    st.markdown("""<div class="hero">
    <svg width="76" height="76" viewBox="0 0 76 76" fill="none" stroke="currentColor" stroke-width="4" aria-hidden="true">
    <rect x="2" y="2" width="72" height="72" rx="19" stroke-opacity=".32"/>
    <path d="M25 26v24m0-6c0-12 26-1 26-18"/><circle cx="25" cy="21" r="5"/>
    <circle cx="25" cy="55" r="5"/><circle cx="51" cy="21" r="5"/></svg>
    <div><small>GITHUB REPOSITORY ANALYST</small><strong>RepoPilot AI</strong>
    Compare languages, read the project overview and ask follow-up questions.</div></div>""",
                unsafe_allow_html=True)
    st.caption("AI sends the repository snapshot, question and recent conversation to Gemini. Keep secrets out of chat.")
    if s.pop('reset_url', False):
        s.url = ''
    with st.form("lookup"):
        left, right = st.columns([3, 1.5], vertical_alignment="bottom")
        url = left.text_input("GitHub repository URL", placeholder="https://github.com/psf/requests", key="url")
        run = right.form_submit_button("Analyze Repository", type="primary", use_container_width=True)
    a, b, _ = st.columns([1, 1.2, 2])
    if a.button("New Chat", use_container_width=True):
        s.chat = []
    if b.button("Clear Analysis", use_container_width=True):
        s.data, s.chat, s.log, s.report, s.repo = None, [], [], "", ""
        s.pending = False
        s.reset_url = True
        st.rerun()

    def answer(question):
        try:
            with st.spinner("RepositoryAnalystAgent is reviewing the evidence…"):
                return analyze(key, s.choices, s.data, s.chat, question, s.style, s.log)
        except Exception:
            s.log.append("Agent · analysis unavailable")
            st.warning("AI request failed. Check model access, quota or network and retry.")
            return ""

    if run:
        s.data, s.chat, s.log, s.report = None, [], [], ""
        try:
            s.repo = parse_repo(url)
            with st.spinner("Reading GitHub…"):
                s.data = collect(s.repo, s.log)
            s.recent = [s.repo] + [r for r in s.recent if r != s.repo][:9]
            if s.token and not save():
                s.storage_warning = True
            s.pending = bool(s.choices)
            st.rerun()
        except ValueError as error:
            st.error(str(error))
    if s.pop("storage_warning", False):
        st.warning("Could not save history to Atlas. Session data is still available.")
    activity = st.empty()
    if s.data:
        info = s.data["info"]
        st.subheader(s.repo)
        st.text(info["description"])
        st.caption(f"Owner · {info['owner']}    /    Default branch · {info['branch']}")
        for col, label, val in zip(st.columns(4), ["Stars", "Forks", "Open issues + PRs", "Languages"],
                                   [info["stars"], info["forks"], info["open_items"],
                                    len(s.data["languages"]) if "languages" in s.data else None]):
            col.metric(label, f"{val:,}" if val is not None else "—")
        left, right = st.columns([2, 3], border=True)
        with left:
            st.markdown("#### Languages")
            langs = s.data.get("languages", {})
            for name, percent in list(langs.items())[:8]:
                st.progress(min(1., percent / 100), text=f"{name} · {percent:.2f}%")
            if langs:
                st.caption("Top languages by bytes")
                with st.expander("All languages"):
                    st.table([{"Language": k, "Share (%)": v} for k, v in langs.items()])
            else:
                st.caption("No language data available.")
        with right:
            st.markdown("#### README overview")
            st.text(s.data.get("readme", {}).get("summary", "README unavailable"))
            if s.data.get("readme", {}).get("text"):
                with st.expander("Source excerpt"):
                    st.code(s.data["readme"]["text"], language="markdown", wrap_lines=True)
        st.markdown("#### Technical explanation")
        if s.choices and not s.report:
            if s.get("pending") or st.button("Generate explanation"):
                s.pending = False
                s.report = answer("Summarize the README, purpose, stack and documented setup steps.")
        if s.report:
            st.text(s.report)
        elif not s.choices:
            st.info("Validate a Gemini key in the sidebar to enable explanations and chat.")
        st.divider()
        st.subheader("Ask RepoPilot")
        for role, msg in s.chat:
            st.chat_message(role).text(msg)
        question = st.chat_input("How do I run this project?", disabled=not s.choices, max_chars=2000)
        if question:
            st.chat_message("user").text(question)
            reply = answer(question)
            if reply:
                s.chat.extend([("user", question), ("assistant", reply)])
                st.chat_message("assistant").text(reply)
    elif not s.log:
        st.info("Paste a public GitHub URL above. No GitHub token required.")
    with activity.container():
        with st.expander("Agent Activity", expanded=bool(s.log and not s.data)):
            st.text("\n".join(s.log) or "Waiting for a repository.")


if __name__ == "__main__":
    main()
