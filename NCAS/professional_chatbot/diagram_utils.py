import streamlit as st
import re


def render_mermaid_image(mermaid_code: str):
    """Renders Mermaid diagram using client-side Mermaid.js (no external API)."""
    if not mermaid_code:
        st.error("Empty diagram code.")
        return

    # Clean markdown fences if present
    mermaid_code = re.sub(r"```mermaid", "", mermaid_code, flags=re.IGNORECASE)
    mermaid_code = re.sub(r"```", "", mermaid_code).strip()

    # Calculate height based on content
    line_count = len(mermaid_code.split("\n"))
    height = min(250 + line_count * 30, 800)

    # Escape backticks for JS embedding
    safe_code = mermaid_code.replace("`", "\\`").replace("${", "\\${")

    html = f"""
    <html>
    <head>
        <script src="https://cdn.jsdelivr.net/npm/mermaid@10.6.1/dist/mermaid.min.js"></script>
    </head>
    <body style="margin:0; padding:0; background:white;">
        <div id="diagram" style="display:flex; justify-content:center; padding:16px;"></div>
        <div id="error" style="display:none; color:red; padding:16px; font-family:monospace;"></div>
        <script>
            mermaid.initialize({{
                startOnLoad: false,
                theme: 'default',
                securityLevel: 'loose',
                er: {{ layoutDirection: 'TB', minEntityWidth: 100, minEntityHeight: 60, entityPadding: 15, fontSize: 14 }},
                flowchart: {{ htmlLabels: true, curve: 'basis' }}
            }});

            async function renderDiagram() {{
                try {{
                    const code = `{safe_code}`;
                    const {{ svg }} = await mermaid.render('mermaid-svg', code);
                    document.getElementById('diagram').innerHTML = svg;
                }} catch (err) {{
                    document.getElementById('error').style.display = 'block';
                    document.getElementById('error').textContent = 'Render error: ' + err.message;
                    console.error(err);
                }}
            }}
            renderDiagram();
        </script>
    </body>
    </html>
    """

    st.components.v1.html(html, height=height, scrolling=True)
