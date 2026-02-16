import re


def sanitize_mermaid(code: str) -> str:
    """Clean up LLM output to extract valid Mermaid code."""
    if not code:
        return ""

    # Remove markdown fences
    code = re.sub(r"```mermaid", "", code, flags=re.IGNORECASE)
    code = re.sub(r"```", "", code)
    code = code.strip()

    # Remove any text before the diagram keyword
    valid_starts = [
        "erDiagram", "classDiagram", "graph", "flowchart",
        "sequenceDiagram", "stateDiagram", "gitGraph", "pie",
        "gantt", "journey", "timeline", "mindmap"
    ]

    lines = code.split("\n")
    start_idx = 0
    for i, line in enumerate(lines):
        for vs in valid_starts:
            if line.strip().startswith(vs):
                start_idx = i
                break

    code = "\n".join(lines[start_idx:]).strip()

    # Fix hyphenated relationship labels in ER diagrams (e.g. "one-to-many" -> "oneToMany")
    # Mermaid erDiagram cannot parse hyphens in labels after the colon
    if code.startswith("erDiagram"):
        fixed_lines = []
        for line in code.split("\n"):
            # Match relationship lines: ENTITY1 ||--o{ ENTITY2 : some-label
            colon_match = re.search(r':\s*(.+)$', line)
            if colon_match and '--' in line:
                label = colon_match.group(1).strip()
                if '-' in label:
                    # Convert hyphenated label to camelCase
                    parts = label.split('-')
                    camel = parts[0] + ''.join(p.capitalize() for p in parts[1:])
                    line = line[:colon_match.start()] + ': ' + camel
            fixed_lines.append(line)
        code = "\n".join(fixed_lines)

    return code


def validate_mermaid_syntax(code: str) -> tuple:
    """Lightweight validation — only reject clearly broken diagrams."""
    if not code or len(code.strip()) < 5:
        return False, "Empty or too short"

    valid_starts = [
        "erDiagram", "classDiagram", "graph", "flowchart",
        "sequenceDiagram", "stateDiagram", "gitGraph", "pie",
        "gantt", "journey", "timeline", "mindmap"
    ]

    first_line = code.strip().split("\n")[0].strip()
    if not any(first_line.startswith(vs) for vs in valid_starts):
        return False, f"Unknown diagram type: {first_line}"

    return True, "Valid"
