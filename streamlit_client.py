import streamlit as st
import requests
import uuid

st.set_page_config(page_title="Chinook Database Chatbot", page_icon="🎵")
st.title("🎵 Chinook Database Chatbot")

if "session_id" not in st.session_state:
    with st.form("session_form"):
        session_id_input = st.text_input("Enter your Session ID (leave blank to create a new one):")
        submitted = st.form_submit_button("Start Session")
        if submitted:
            if session_id_input.strip():
                st.session_state.session_id = session_id_input.strip()
            else:
                st.session_state.session_id = str(uuid.uuid4())
            st.session_state.messages = []
            st.success(f"✅ Your session ID: {st.session_state.session_id}")

if "session_id" in st.session_state:
    def query_mcp(question: str):
        try:
            response = requests.post(
                "http://127.0.0.1:8000/call_tool",
                json={
                    "tool": "rag_query",
                    "args": {
                        "question": question,
                        "session_id": st.session_state.session_id
                    }
                },
                timeout=30,
            )
            if response.status_code == 200:
                data = response.json()
                output = data.get("output", {})

                if isinstance(output, dict):
                    return {
                        "answer": output.get("answer", "No answer found."),
                        "sql_query": output.get("sql_query", ""),
                        "tables_used": output.get("tables_used", [])
                    }
                elif isinstance(output, str):
                    return {"answer": output, "sql_query": "", "tables_used": []}
                else:
                    return {"answer": "Unexpected response format.", "sql_query": "", "tables_used": []}

            return {"answer": f"Server returned {response.status_code}: {response.text}", "sql_query": "", "tables_used": []}
        except Exception as e:
            return {"answer": f"Connection error: {e}", "sql_query": "", "tables_used": []}

    user_input = st.chat_input("Ask a question about the Chinook database")
    if user_input:
        with st.spinner("Thinking..."):
            result = query_mcp(user_input)

        st.session_state.messages.append({"role": "user", "content": user_input})
        st.session_state.messages.append({"role": "assistant", "content": result["answer"]})

        st.chat_message("assistant").write(result["answer"])

        # Show query executed in an expandable section
        with st.expander("Query Details"):
            st.write("**Generated SQL Query:**")
            st.code(result["sql_query"] or "N/A", language="sql")
            st.write("**Tables Used:**", ", ".join(result["tables_used"]) if result["tables_used"] else "N/A")

    for msg in st.session_state.messages[:-1]:       # avoid duplicate last assistant message
        st.chat_message(msg["role"]).write(msg["content"])
