from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_DIR = ROOT / "ai_knowledge"
WORD_RE = re.compile(r"[a-zA-Z0-9_+-]+|[\u0980-\u09FF]+")

def tokens(text):
    return set(WORD_RE.findall(text.lower()))

def load_documents():
    files = []
    main = ROOT / "knowledge.txt"

    if main.exists():
        files.append(main)

    files.extend(
        p for p in KNOWLEDGE_DIR.rglob("*")
        if p.is_file()
        and p.suffix.lower() in (".txt", ".md")
        and p.name != "brain.py"
    )

    chunks = []
    for path in files:
        try:
            if path.stat().st_size > 1_000_000:
                continue

            text = path.read_text(encoding="utf-8")
            for part in re.split(r"\n\s*\n", text):
                part = part.strip()
                if not part:
                    continue

                while len(part) > 1200:
                    chunks.append((str(path.name), part[:1200]))
                    part = part[1200:]

                if part:
                    chunks.append((str(path.name), part))
        except (OSError, UnicodeError):
            continue

    return chunks

def search(query, top_k=3, max_chars=6000):
    query_words = tokens(query)
    if not query_words:
        return ""

    results = []
    for source, content in load_documents():
        words = tokens(content)
        overlap = query_words & words

        if not overlap:
            continue

        score = len(overlap) / len(query_words)
        results.append((score, source, content))

    results.sort(key=lambda x: x[0], reverse=True)

    output = []
    used = 0

    for score, source, content in results[:top_k]:
        item = f"[Source: {source}]\n{content}"
        if used + len(item) > max_chars:
            break
        output.append(item)
        used += len(item)

    return "\n\n".join(output)

if __name__ == "__main__":
    docs = load_documents()
    print("SAMIM AI Brain Engine")
    print("Indexed knowledge chunks:", len(docs))
    result = search("AI Engineering Python LLM Agent")
    print("Search test:", "PASS" if result else "NO MATCH YET")
    if result:
        print(result[:1500])
