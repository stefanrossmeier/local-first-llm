"""Minimal in-memory Streamlit chat with actual tool execution traces."""
import streamlit as st

from agent import make_agent, run_agent, tool_trace

st.set_page_config(page_title="Local Agent")
st.title("Local Agent")
st.caption("Local inference, local documents, two tools. No cloud API.")
try:
    # Resources are shared within this single-user process, never chat history.
    @st.cache_resource
    def resources():
        return make_agent()

    runner, cfg = resources()
except Exception as exc:
    st.error(f"Startup failed: {exc}. Run ./setup.sh, then ./run.sh.")
    st.stop()
st.caption(f"Model: {cfg['CHAT_MODEL']} · Thinking disabled · CPU inference can take minutes.")
if st.button("Clear chat"):
    st.session_state.turns = []
    st.rerun()
st.session_state.setdefault("turns", [])
st.info("Try: I want to order three Tern-X17 robots for delivery to Germany. "
        "What is the total cost including shipping, and how long is the warranty?")


def display(turn):
    with st.chat_message("user"):
        st.write(turn["question"])
    with st.chat_message("assistant"):
        for event in turn["trace"]:
            with st.expander(f"Tool: {event['name']} ({event['status']})"):
                st.json(event["arguments"])
                st.text(event["result"])
                if event["sources"]:
                    st.caption("Retrieved sources: " + ", ".join(event["sources"]))
        if turn["error"]:
            st.error(turn["error"])
        else:
            st.write(turn["answer"])


for turn in st.session_state.turns:
    display(turn)
if question := st.chat_input("Ask a question", max_chars=1000):
    with st.chat_message("user"):
        st.write(question)
    with st.spinner("Running the local agent…"):
        successful = [t for t in st.session_state.turns if not t["error"]]
        result = run_agent(runner, cfg, question, successful)
    st.session_state.turns.append({"question": question, "answer": result["answer"],
                                   "error": result["error"], "trace": tool_trace(result["messages"])})
    st.session_state.turns = st.session_state.turns[-8:]
    st.rerun()
