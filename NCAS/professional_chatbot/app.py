import streamlit as st

from rag_engine import query_rag
from diagram_logic import sanitize_mermaid, validate_mermaid_syntax
from diagram_utils import render_mermaid_image


st.set_page_config(
    page_title="NCAS CHATBOT",
    layout="wide"
)


st.markdown("""
#  NCAS CHATBOT  
""")

if "messages" not in st.session_state:
    st.session_state.messages = []  # each item is a dict



# RENDER CHAT HISTORY

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):

        # ---- TEXT MESSAGE ----
        if msg["type"] == "text":
            st.markdown(msg["content"])

        # ---- DIAGRAM MESSAGE ----
        elif msg["type"] == "diagram":
            st.markdown(msg["content"])  # short explanation
            render_mermaid_image(msg["diagram"])


# --------------------------------------------------
# USER INPUT
# --------------------------------------------------
query = st.chat_input("Ask about the project, code, ER diagrams, architecture...")

if query:
    # ---- ADD USER MESSAGE ----
    st.session_state.messages.append({
        "role": "user",
        "type": "text",
        "content": query
    })

    with st.chat_message("user"):
        st.markdown(query)

    # ---- PREPARE HISTORY FOR RAG (TEXT ONLY) ----
    history_text = [
        f"{m['role']}: {m['content']}"
        for m in st.session_state.messages
        if m["type"] == "text"
    ]

    # ---- GET RESPONSE FROM RAG ----
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            response = query_rag(query, history_text)

        # ---- TEXT RESPONSE ----
        if response["type"] == "text":
            st.markdown(response["content"])

            st.session_state.messages.append({
                "role": "assistant",
                "type": "text",
                "content": response["content"]
            })

        # ---- DIAGRAM RESPONSE ----
        elif response["type"] == "diagram":
            safe_diagram = sanitize_mermaid(response["diagram"])
            
            # Validate the diagram syntax
            is_valid, error_msg = validate_mermaid_syntax(safe_diagram)
            
            if not is_valid:
                st.error(f"⚠️ **Diagram Validation Error:** {error_msg}")
                st.code(safe_diagram, language="mermaid")
                st.info("💡 **Tip:** Try asking for the diagram again with more specific details.")
                
                # Store error in session
                st.session_state.messages.append({
                    "role": "assistant",
                    "type": "text",
                    "content": f"Diagram generation failed due to syntax error: {error_msg}"
                })
            else:
                st.markdown(response["content"])  # e.g. "Diagram generated successfully"
                render_mermaid_image(safe_diagram)

                st.session_state.messages.append({
                    "role": "assistant",
                    "type": "diagram",
                    "content": response["content"],
                    "diagram": safe_diagram
                })
