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
    st.markdown("""<style>
    .block-container{max-width:1180px;padding-top:3.5rem}
    .hero{background:linear-gradient(115deg,#0d1117,#142d45);color:white;
    border:1px solid #334861;border-radius:14px;padding:24px;margin-bottom:18px}
    .hero strong{font:700 30px system-ui}.hero small{color:#79e4ac;letter-spacing:2px}
    [data-testid="stMetric"]{border:1px solid #848d974d;border-radius:12px;padding:14px}
    button[kind="primary"]{background:#18783a;color:white;border-color:#238636}
    </style>""", unsafe_allow_html=True)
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

    st.markdown("""<div class="hero"><small>GITHUB / REPOSITORY INTELLIGENCE</small><br>
    <strong>RepoPilot AI</strong><br>Explore a public repository and ask how it works.</div>""",
                unsafe_allow_html=True)
    st.caption("AI sends the repository snapshot, question and recent conversation to Gemini. Keep secrets out of chat.")
    if s.pop('reset_url', False):
        s.url = ''
    with st.form("lookup"):
        left, right = st.columns([4, 1.5], vertical_alignment="bottom")
        url = left.text_input("GitHub repository URL", placeholder="https://github.com/psf/requests", key="url")
        run = right.form_submit_button("Analyze Repository", type="primary", use_container_width=True)
    a, b, _ = st.columns([1, 1.2, 3])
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
        left, right = st.columns([2, 3])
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
