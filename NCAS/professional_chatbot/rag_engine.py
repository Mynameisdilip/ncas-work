import os
import re
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

load_dotenv()


def is_diagram_query(query: str) -> bool:
    """Only returns True if the user EXPLICITLY asks for a diagram."""
    q = query.lower()

    # Must contain an explicit diagram-request word
    diagram_words = [
        "diagram", "flowchart", "draw", "visualize",
        "visualization", "illustrate", "gantt", "mindmap"
    ]
    has_diagram_word = any(w in q for w in diagram_words)

    # Also check for multi-word patterns like "er diagram", "class diagram"
    diagram_phrases = [
        "er diagram", "class diagram", "sequence diagram",
        "state diagram", "architecture diagram",
        "show me a diagram", "generate diagram",
        "give diagram", "create diagram",
        "give er", "give me er", "draw er",
    ]
    has_diagram_phrase = any(p in q for p in diagram_phrases)

    return has_diagram_word or has_diagram_phrase


def is_codebase_related(query: str, context: str) -> bool:
    """Check if the query is related to the codebase."""
    q = query.lower()

    # Code-related keywords (only words that won't false-match)
    code_keywords = [
        "code", "function", "method", "file", "project",
        "module", "api", "database", "schema", "entity", "model",
        "controller", "service", "repository", "import", "package",
        "variable", "error", "bug", "logic", "implement", "structure",
        "architecture", "explain", "how does", "how is",
        "what does", "what is", "describe", "summary", "overview",
        "endpoint", "route", "config", "spring", "java", "python",
        "html", "css", "javascript", "sql", "table", "column",
        "annotation", "dependency", "build", "test", "deploy",
        "course", "student", "enrollment", "library", "user",
        "login", "auth", "admin", "crud", "rest", "mvc",
        "component", "template", "frontend", "backend", "server",
        "class", "layer", "security", "jwt", "token", "password",
        "codebase", "code base", "program", "application", "app",
        "diagram", "flow", "work", "run", "call", "calling",
    ]

    if any(k in q for k in code_keywords):
        return True

    # Check overlap with codebase context
    query_words = set(q.split())
    context_lower = context.lower()
    matches = sum(1 for w in query_words if len(w) > 3 and w in context_lower)
    if matches >= 1:
        return True

    return False


def query_rag(query: str, history: list) -> dict:
    try:
        embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )

        db = FAISS.load_local(
            "vector_store",
            embeddings,
            allow_dangerous_deserialization=True
        )

        retriever = db.as_retriever(search_kwargs={"k": 5})
        docs = retriever.invoke(query)

        context = "\n\n".join(
            d.page_content for d in docs
        ) if docs else ""

        llm = ChatGroq(
            model="llama-3.1-8b-instant",
            temperature=0.2,
            groq_api_key=os.getenv("GROQ_API_KEY")
        )

        # Block off-topic queries
        if not is_codebase_related(query, context):
            return {
                "type": "text",
                "content": "Please rephrase the text.",
                "diagram": None
            }

        # Only generate diagram if user EXPLICITLY asked for one
        if is_diagram_query(query):

            prompt = f"""You are a Mermaid.js diagram generator. Output ONLY valid Mermaid code. No explanation. No markdown fences.

ER DIAGRAM RULES (CRITICAL):
- Use erDiagram as the first line
- Entity names: single words, PascalCase, NO hyphens, NO spaces
- Attributes: indent with spaces, format is "type name" e.g. "string courseName"
- Relationships: ENTITY1 ||--o{{ ENTITY2 : labelWord
- Relationship labels MUST be a single word with NO hyphens. Use camelCase.
  GOOD: has, contains, belongsTo, enrolledIn
  BAD: one-to-many, has-many, belongs-to

Example of VALID erDiagram:
erDiagram
    Course {{
        string courseId
        string courseName
        int credits
    }}
    Student {{
        string studentId
        string name
    }}
    Course ||--o{{ Enrollment : has
    Student ||--o{{ Enrollment : enrolledIn

OTHER DIAGRAM TYPES:
- classDiagram, flowchart TD, sequenceDiagram - use standard Mermaid syntax
- Same rule: NO hyphens in any names or labels

Codebase context:
{context}

User request:
{query}
"""

            result = llm.invoke(prompt)
            diagram = result.content.strip() if result else ""

            return {
                "type": "diagram",
                "content": "Diagram generated successfully from your codebase:",
                "diagram": diagram
            }

        # Text response (default)
        else:
            prompt = f"""You are NCAS Chatbot, an expert assistant for this specific codebase ONLY.

STRICT RULES:
1. ONLY answer using the codebase context provided below. Do NOT use any outside knowledge.
2. If the question cannot be answered from the context, say: "I could not find this information in the codebase. Please rephrase the text."
3. Reference specific files, classes, functions, and code snippets from the context.
4. Be precise and accurate. Do NOT hallucinate or make up information.
5. Do NOT generate diagrams unless the user explicitly asks for one.

Codebase context:
{context}

Conversation history (last 6 messages):
{history[-6:] if len(history) > 6 else history}

User question:
{query}

Answer based ONLY on the codebase context above:"""

            result = llm.invoke(prompt)
            answer = result.content.strip() if result else ""

            return {
                "type": "text",
                "content": answer,
                "diagram": None
            }

    except Exception as e:
        return {
            "type": "text",
            "content": f"System Error: {str(e)}",
            "diagram": None
        }
