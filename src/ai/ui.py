"""Chat state only lives in the current Streamlit browser session."""

import os
import streamlit as st
from ..chat import converse, examples


def setting(name, default=""):
    env = os.getenv(name, "").strip()
    if env:
        return env
    try:
        return str(st.secrets.get(name, default)).strip()
    except (FileNotFoundError, KeyError):
        return default


def show_reply(reply):
    st.markdown("**" + reply["title"] + "**")
    st.caption(reply.get("mode", "Local"))
    if reply.get("explanation"):
        st.text(reply["explanation"])
    st.write(reply["note"])
    if "frame" in reply:
        st.dataframe(reply["frame"], hide_index=True, width="stretch")
    if "sql" in reply:
        with st.expander("SQL and parameters"):
            st.code(reply["sql"], language="sql")
            if reply.get("params"):
                st.write("Bound values", reply["params"])
    if reply.get("source"):
        st.caption("Data file · " + reply["source"])
    if reply.get("sources"):
        with st.expander("Retrieved report and documentation excerpts"):
            st.caption(
                "These excerpts describe the full study. The table above reflects your selected scope."
            )
            for name, chunk in reply["sources"]:
                st.markdown("**" + name + "**")
                st.text(chunk)


def chat_panel(get_data):
    st.subheader("Ask the data")
    key = setting("GROQ_API_KEY")
    model = setting("GROQ_MODEL", "llama-3.3-70b-versatile")
    controls, reset = st.columns([3, 1])
    with controls:
        online = st.toggle(
            "Groq explanations",
            value=bool(key),
            disabled=not bool(key),
            key="owl_online",
        )
    if reset.button("Clear chat", key="owl_reset"):
        st.session_state["owl_history"] = []
        st.session_state["owl_context"] = {}
    if online:
        st.caption(
            "Groq receives the current question, aggregate results and selected project excerpts. Keep personal details and credentials out of chat. Turn off to stay local."
        )
    else:
        st.caption(
            "Local mode · No Groq requests. SQL, document search and follow-ups remain available."
        )
    st.caption(
        "Ask about the full study or specify a city, week and time band. Operations filters do not carry into chat."
    )
    with st.expander("Try these questions"):
        st.write(
            [
                "Compare Mumbai and Bengaluru for week 5",
                "What about week 6?",
                "Why is Hyderabad losing money at night?",
                "What if rider costs decrease by 20%?",
                "What happens if we remove free delivery?",
                "Explain the experiment",
                "Should Zippto discontinue night delivery?",
                "Why is the forecast identical every week?",
                "What mistakes did AI make?",
            ]
        )
        st.write("Use Q1 through Q12 for the official answers.")
        st.write([f"Q{i} · " + x.split("|")[0] for i, x in enumerate(examples, 1)])
    history = st.session_state.setdefault("owl_history", [])
    question = st.chat_input("Ask about Zippto", max_chars=640)
    if question:
        if "gsk_" in question.casefold() or (key and key in question):
            st.warning(
                "Credentials are not accepted in chat. Configure the key privately in Streamlit secrets."
            )
            return
        with st.spinner("Checking the project data…"):
            get_data()
            reply = converse(
                question,
                st.session_state.get("owl_context", {}),
                key if online else "",
                model,
            )
        if reply.get("context"):
            st.session_state["owl_context"] = reply["context"]
        history.append((question, reply))
        del history[:-10]
    for question, reply in history:
        with st.chat_message("user"):
            st.text(question)
        with st.chat_message("assistant"):
            show_reply(reply)
