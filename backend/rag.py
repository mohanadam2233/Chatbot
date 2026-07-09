import re
import hashlib
import uuid
from io import BytesIO

from docx import Document
from pypdf import PdfReader
from pptx import Presentation

from config import TOP_K, DEEPSEEK_API_KEY
from extensions import collection, embedder
from models import db, Material, ChatMessage
from openai import OpenAI


# ── DeepSeek client ───────────────────────────────────────────────────────────

ds_client = (
    OpenAI(api_key=DEEPSEEK_API_KEY, base_url="https://api.deepseek.com")
    if DEEPSEEK_API_KEY else None
)

# ── Constants ─────────────────────────────────────────────────────────────────

# Cosine distance threshold: 0 = identical, 2 = opposite.
# Chunks with distance >= this value are treated as irrelevant.
RELEVANCE_THRESHOLD = 1.3

# Maximum chunks fed to the LLM per request (keeps token cost under control).
MAX_CONTEXT_CHUNKS = 15

# ── Intent-detection regexes ──────────────────────────────────────────────────

_RE_CHAPTER = re.compile(
    r"\b(?:chapter|ch\.?|section)\s*(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b",
    re.IGNORECASE,
)

# ── Q&A generation (questions + answers shown together) ──────────────────────
# Matches: "Q&A", "make Q&A", "generate Q&A", "questions and answers",
#          "generate questions and answers", "q and a", etc.
_RE_QNA = re.compile(
    r"\b(generate[\s_]questions?[\s_]and[\s_]answers?"
    r"|questions?[\s_]and[\s_]answers?"
    r"|generate[\s_]q\s*(?:&|and)\s*a"
    r"|make[\s_]q\s*(?:&|and)\s*a"
    r"|create[\s_]q\s*(?:&|and)\s*a"
    r"|q\s*(?:&|and)\s*a)\b",
    re.IGNORECASE,
)

# ── Quiz generation (MCQ with hidden answer key) ──────────────────────────────
# Matches: "quiz", "quize", "make quiz", "test me", "MCQ", "practice test", etc.
# Intentionally does NOT match Q&A patterns — those are caught by _RE_QNA above.
_RE_QUIZ = re.compile(
    r"\b(quiz+(?:e|z)?|generate[\s_]quiz+(?:e|z)?|make[\s_]quiz+(?:e|z)?"
    r"|create[\s_]quiz+(?:e|z)?|test[\s_]me|question[\s_]me|quiz[\s_]me"
    r"|mcq|practice[\s_](?:test|questions?))\b",
    re.IGNORECASE,
)

_RE_SUMMARY = re.compile(
    r"\b(summar(?:y|ize|ise|ized?)|overview|recap|brief"
    r"|explain[\s_]chapter|chapter[\s_]summary)\b",
    re.IGNORECASE,
)


# ═══════════════════════════════════════════════════════════════════════════════
# FILE PROCESSING
# ═══════════════════════════════════════════════════════════════════════════════

def _compute_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _chapter_label_from_filename(filename: str) -> str | None:
    """
    'chapter 1.pptx' → 'Chapter 1'
    'Chapter_2.pdf'  → 'Chapter 2'
    Returns None if filename doesn't look like a chapter file.
    """
    stem = filename.rsplit(".", 1)[0].replace("_", " ").strip()
    if re.match(r"^(chapter|section)\s*\d+", stem, re.IGNORECASE):
        return stem.title()
    return None


def _chapter_label_from_text(text_chunk: str) -> str | None:
    """
    Look for a 'Chapter X' / 'Section X' heading in the first 3 lines of a chunk.
    Returns the heading string or None.
    """
    for line in text_chunk.split("\n")[:3]:
        if re.match(r"^\s*(chapter|section)\s*\d+", line, re.IGNORECASE):
            return line.strip()
    return None


def _resolve_chapter(text_chunk: str, filename: str) -> str:
    """Priority: text heading → filename → 'General Content'."""
    return (
        _chapter_label_from_text(text_chunk)
        or _chapter_label_from_filename(filename)
        or "General Content"
    )


# Patterns that indicate a chunk is raw XML/ZIP metadata, not real slide content
_RE_JUNK = re.compile(
    r"(ppt/slides/slide\d+\.xml"
    r"|slideLayout\d+\.xml"
    r"|slideMaster\d+\.xml"
    r"|notesSlide\d+\.xml"
    r"|<\?xml|xmlns:|<a:t>|<p:sp>|\.rels"
    r"|fntdata|\.png|\.fntdata)",
    re.IGNORECASE,
)


def _is_junk_chunk(text: str) -> bool:
    """Return True if the chunk looks like raw XML / ZIP manifest, not real content."""
    if _RE_JUNK.search(text):
        return True
    words = text.split()
    if not words:
        return True
    path_like = sum(1 for w in words if "/" in w or w.endswith(".xml") or w.endswith(".rels"))
    if path_like / len(words) > 0.3:
        return True
    return False


def _extract_text(file_bytes: bytes, filename: str) -> str:
    """
    Extract readable plain text from PDF, PPTX, PPT, DOCX, or plain-text files.
    Each PPTX slide is extracted shape-by-shape so bullet lists are preserved.
    """
    ext = filename.rsplit(".", 1)[-1].lower()

    if ext == "pdf":
        reader = PdfReader(BytesIO(file_bytes))
        pages = [(page.extract_text() or "") for page in reader.pages]
        return "\n".join(pages)

    if ext in ("pptx", "ppt"):
        try:
            prs = Presentation(BytesIO(file_bytes))
        except Exception:
            return ""
        slide_texts = []
        for slide_num, slide in enumerate(prs.slides, start=1):
            lines = [f"--- Slide {slide_num} ---"]
            for shape in slide.shapes:
                if not shape.has_text_frame:
                    continue
                for para in shape.text_frame.paragraphs:
                    line = para.text.strip()
                    if not line:
                        continue
                    prefix = ("- " if para.level > 0 else "")
                    lines.append(prefix + line)
            if len(lines) > 1:
                slide_texts.append("\n".join(lines))
        return "\n\n".join(slide_texts)

    if ext == "docx":
        doc = Document(BytesIO(file_bytes))
        return "\n".join(p.text for p in doc.paragraphs)

    return file_bytes.decode("utf-8", errors="ignore")


def _chunk_text(text: str, chunk_size: int = 400, overlap: int = 80) -> list[str]:
    """
    Split text into overlapping word-count chunks.
    Chunks that look like raw XML/ZIP metadata are silently dropped.
    """
    words = text.split()
    step  = max(1, chunk_size - overlap)
    chunks = []
    for i in range(0, len(words), step):
        chunk = " ".join(words[i : i + chunk_size])
        if chunk and not _is_junk_chunk(chunk):
            chunks.append(chunk)
    return chunks


def process_and_index_file(
    file_bytes: bytes, filename: str, semester: str, subject_name: str
) -> bool:
    """
    Extract → chunk → embed → store in ChromaDB + SQL.
    Returns False if the file was already indexed or has no extractable text.
    """
    norm_semester = semester.lower().strip()
    norm_subject  = subject_name.strip()

    file_hash = _compute_hash(file_bytes)
    if Material.query.filter_by(file_hash=file_hash).first():
        return False

    text = _extract_text(file_bytes, filename)
    if not text.strip():
        return False

    chunks     = _chunk_text(text)
    embeddings = embedder.encode(chunks).tolist()

    ids = [f"{norm_semester}_{norm_subject}_{uuid.uuid4().hex[:12]}" for _ in chunks]

    metadatas = [
        {
            "semester":    norm_semester,
            "subject":     norm_subject,
            "source":      filename,
            "chapter":     _resolve_chapter(chunk, filename),
            "chunk_index": i,
        }
        for i, chunk in enumerate(chunks)
    ]

    collection.add(documents=chunks, embeddings=embeddings, ids=ids, metadatas=metadatas)

    db.session.add(Material(
        semester     = norm_semester,
        subject_name = norm_subject,
        file_name    = filename,
        file_path    = f"uploaded://{norm_semester}/{norm_subject}/{filename}",
        file_hash    = file_hash,
    ))
    db.session.commit()
    return True


# ═══════════════════════════════════════════════════════════════════════════════
# CHROMADB HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _vector_query(
    embedding: list, n: int, where: dict | None = None
) -> tuple[list, list, list]:
    """Run a ChromaDB similarity query. Returns (docs, metas, distances)."""
    kwargs = dict(
        query_embeddings=[embedding],
        n_results=n,
        include=["documents", "metadatas", "distances"],
    )
    if where:
        kwargs["where"] = where
    res = collection.query(**kwargs)
    return (
        res.get("documents",  [[]])[0],
        res.get("metadatas",  [[]])[0],
        res.get("distances",  [[]])[0],
    )


def _filter_by_relevance(
    docs: list, metas: list, distances: list,
    exclude_subject: str | None = None,
    exclude_semester: str | None = None,
) -> list[tuple]:
    """Return (doc, meta) pairs that pass the relevance gate."""
    return [
        (d, m)
        for d, m, dist in zip(docs, metas, distances)
        if dist < RELEVANCE_THRESHOLD
        and (not exclude_subject  or m.get("subject")  != exclude_subject)
        and (not exclude_semester or m.get("semester") != exclude_semester)
    ]


def _get_subject_chapters(norm_semester: str, norm_subject: str) -> list[str]:
    """
    Return a sorted list of distinct chapter labels for a subject.
    """
    res   = collection.get(
        where={"$and": [{"semester": norm_semester}, {"subject": norm_subject}]},
        include=["metadatas"],
    )
    metas = res.get("metadatas") or []

    chapters: set[str] = set()
    for m in metas:
        ch = m.get("chapter", "")
        if ch and ch != "General Content":
            chapters.add(ch)
        else:
            label = _chapter_label_from_filename(m.get("source", ""))
            if label:
                chapters.add(label)

    return sorted(chapters) or ["General Content"]


def _fetch_chapter_chunks(
    norm_semester: str, norm_subject: str, chapter_label: str, limit: int = 30
) -> list[str]:
    """
    Retrieve text chunks for a specific chapter.
    Tries exact metadata match first; falls back to fuzzy filename match.
    """
    res  = collection.get(
        where={"$and": [
            {"semester": norm_semester},
            {"subject":  norm_subject},
            {"chapter":  chapter_label},
        ]},
        include=["documents"],
        limit=limit,
    )
    docs = res.get("documents") or []
    if docs:
        return docs

    all_res  = collection.get(
        where={"$and": [{"semester": norm_semester}, {"subject": norm_subject}]},
        include=["documents", "metadatas"],
        limit=500,
    )
    all_docs   = all_res.get("documents") or []
    all_metas  = all_res.get("metadatas") or []
    needle     = chapter_label.lower()

    return [
        d for d, m in zip(all_docs, all_metas)
        if needle in m.get("chapter", "").lower()
        or needle in m.get("source",  "").lower()
    ][:limit]


# ═══════════════════════════════════════════════════════════════════════════════
# LLM HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _call_llm(system_prompt: str, user_prompt: str) -> str:
    """Single place for all DeepSeek calls. Returns the response text."""
    try:
        resp = ds_client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_prompt},
            ],
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"⚠️ LLM error: {e}"


def _chat_history(session_id: str, last_n: int = 6) -> str:
    rows = (
        ChatMessage.query
        .filter_by(session_id=session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()[-last_n:]
    )
    return "\n".join(f"{r.role_name.upper()}: {r.message_text}" for r in rows)


def _detect_chapter(question: str) -> str | None:
    """Extract 'chapter N' / 'section N' from the question, or return None."""
    m = _RE_CHAPTER.search(question)
    return m.group(0).strip() if m else None


# ═══════════════════════════════════════════════════════════════════════════════
# QUIZ  (MCQ with hidden answer key — interactive mode)
# ═══════════════════════════════════════════════════════════════════════════════

def _build_quiz(
    session_id: str, norm_semester: str, norm_subject: str,
    chapter_label: str | None, question: str,
) -> dict:
    available = _get_subject_chapters(norm_semester, norm_subject)

    if not chapter_label:
        options = "\n".join(f"- {c}" for c in available)
        return {
            "answer": (
                "📝 **Quiz Mode**\n\n"
                "Which chapter would you like to be quizzed on?\n\n"
                f"{options}\n\n"
                "_Reply with e.g. **quiz me chapter 1**_"
            ),
            "sources": [],
            "mode": "quiz",
            "chapters": available,
        }

    matched = next(
        (c for c in available if chapter_label.lower() in c.lower()), None
    )
    if matched:
        chunks = _fetch_chapter_chunks(norm_semester, norm_subject, matched)
        display_label = matched
    else:
        all_res = collection.get(
            where={"$and": [{"semester": norm_semester}, {"subject": norm_subject}]},
            include=["documents"], limit=30,
        )
        chunks = all_res.get("documents") or []
        display_label = chapter_label

    if not chunks:
        return {
            "answer": f"⚠️ No content found for **{norm_subject}**. Please upload materials first.",
            "sources": [],
        }

    context = "\n\n".join(chunks[:MAX_CONTEXT_CHUNKS])

    system = (
        f"You are a strict quiz generator for {norm_subject} ({norm_semester}). "
        "Generate questions ONLY from the provided content. Never use outside knowledge."
    )

    user = f"""Generate a **10-question multiple-choice quiz** from the content below.

FORMAT — use this EXACT structure for every question. Each option MUST be on its own line with a blank line before A):

**Q1.** Question text here

A) Option one
B) Option two
C) Option three
D) Option four

**Q2.** Next question here

A) Option one
B) Option two
C) Option three
D) Option four

(continue for all 10 questions in the exact same format)

After all 10 questions, add this exact separator line and then the answer key:

---ANSWER KEY---
Q1: B
Q2: A
Q3: D
Q4: C
Q5: B
Q6: A
Q7: C
Q8: D
Q9: B
Q10: A

RULES:
- CRITICAL: put a blank line between the question text and the first option (A).
- Each option A) B) C) D) must be on its own separate line.
- Never put options on the same line as the question.
- The separator must be exactly: ---ANSWER KEY---
- Answer key format must be exactly: Q#: Letter (e.g. Q1: B)
- One answer per line, no extra text after the letter.
- Bold each question number like **Q1.**
- Cover different parts of the content, not just the first paragraph.
- Prefer questions about definitions, concepts, and lists from the slides.
- Do NOT use any outside knowledge.

Content ({display_label} | {norm_subject}):
{context}"""

    answer = _call_llm(system, user)
    return {
        "answer": answer,
        "sources": [{"chapter": display_label, "subject": norm_subject}],
        "mode": "quiz",
        "quiz_label": f"📝 Quiz — {display_label} ({norm_subject})",
    }


# ═══════════════════════════════════════════════════════════════════════════════
# Q&A GENERATION  (questions + full answers shown together)
# ═══════════════════════════════════════════════════════════════════════════════

def _build_qna(
    session_id: str, norm_semester: str, norm_subject: str,
    chapter_label: str | None, question: str,
) -> dict:
    """
    Generate a list of questions WITH their full answers shown immediately.
    This is different from quiz mode where answers are hidden until revealed.
    """
    available = _get_subject_chapters(norm_semester, norm_subject)

    if not chapter_label:
        options = "\n".join(f"- {c}" for c in available)
        return {
            "answer": (
                "❓ **Q&A Generation Mode**\n\n"
                "Which chapter would you like Q&A generated for?\n\n"
                f"{options}\n\n"
                "_Reply with e.g. **generate Q&A chapter 1**_"
            ),
            "sources": [],
            "mode": "qna",
            "chapters": available,
        }

    matched = next(
        (c for c in available if chapter_label.lower() in c.lower()), None
    )
    if matched:
        chunks = _fetch_chapter_chunks(norm_semester, norm_subject, matched)
        display_label = matched
    else:
        all_res = collection.get(
            where={"$and": [{"semester": norm_semester}, {"subject": norm_subject}]},
            include=["documents"], limit=30,
        )
        chunks = all_res.get("documents") or []
        display_label = chapter_label

    if not chunks:
        return {
            "answer": f"⚠️ No content found for **{norm_subject}**. Please upload materials first.",
            "sources": [],
        }

    context = "\n\n".join(chunks[:MAX_CONTEXT_CHUNKS])

    system = (
        f"You are a strict academic Q&A generator for {norm_subject} ({norm_semester}). "
        "Generate questions and detailed answers ONLY from the provided content. "
        "Never use outside knowledge."
    )

    user = f"""Generate **10 questions with full answers** from the content below.

FORMAT — use this EXACT structure for every Q&A pair. The Answer MUST be on a NEW LINE after the question:

**Q1.** Question text here

**Answer:** Full detailed answer here, explaining the concept clearly.

**Q2.** Next question here

**Answer:** Full detailed answer here.

(continue for all 10 pairs in the exact same format)

RULES:
- CRITICAL: always put a blank line between the question and the **Answer:** line.
- Never put the answer on the same line as the question.
- Each question must have a complete, detailed answer (2–4 sentences minimum).
- Bold each question number like **Q1.** and bold the **Answer:** label.
- Cover different parts of the content — definitions, concepts, processes, lists.
- Answers should be written in full sentences, not just one word.
- If a concept has sub-points from the slides, include them in the answer.
- Do NOT use any outside knowledge.
- Do NOT use MCQ format — these are open-ended questions with written answers.

Content ({display_label} | {norm_subject}):
{context}"""

    answer = _call_llm(system, user)
    return {
        "answer": answer,
        "sources": [{"chapter": display_label, "subject": norm_subject}],
        "mode": "qna",
        "qna_label": f"❓ Q&A — {display_label} ({norm_subject})",
    }


# ═══════════════════════════════════════════════════════════════════════════════
# SUMMARY
# ═══════════════════════════════════════════════════════════════════════════════

def _build_summary(
    session_id: str, norm_semester: str, norm_subject: str,
    chapter_label: str | None, question: str,
) -> dict:
    available = _get_subject_chapters(norm_semester, norm_subject)

    if not chapter_label:
        options = "\n".join(f"- {c}" for c in available)
        return {
            "answer": (
                "📄 **Summary Mode**\n\n"
                "Which chapter would you like summarised?\n\n"
                f"{options}\n\n"
                "_Reply with e.g. **summarize chapter 2**_"
            ),
            "sources": [],
            "mode": "summary",
            "chapters": available,
        }

    matched = next(
        (c for c in available if chapter_label.lower() in c.lower()), None
    )
    if matched:
        chunks = _fetch_chapter_chunks(norm_semester, norm_subject, matched)
        display_label = matched
    else:
        all_res = collection.get(
            where={"$and": [{"semester": norm_semester}, {"subject": norm_subject}]},
            include=["documents"], limit=30,
        )
        chunks = all_res.get("documents") or []
        display_label = chapter_label

    if not chunks:
        return {
            "answer": f"⚠️ No content found for **{norm_subject}**. Please upload materials first.",
            "sources": [],
        }

    context = "\n\n".join(chunks[:MAX_CONTEXT_CHUNKS])

    system = (
        f"You are a strict academic summariser for {norm_subject} ({norm_semester}). "
        "Summarise ONLY the provided content. Never use outside knowledge."
    )
    user = f"""Write a **structured summary** of the chapter content below.

FORMAT:
## 📌 Overview
2–3 sentence paragraph describing what this chapter covers.

## 🔑 Key Concepts
For each major concept or topic found in the slides:
### Concept Name
- Definition or explanation
- Any sub-points or examples from the slides

## 📋 Key Takeaways
- Bullet point 1
- Bullet point 2
- Bullet point 3
(3–5 bullets)

RULES:
- Bold all **key terms**.
- If the slides contain lists, reproduce them as bullet points.
- If a slide only has a title and bullets, explain each bullet clearly.
- Do NOT use any outside knowledge — only what is in the content below.
- Aim for 400–600 words.

Content ({display_label} | {norm_subject}):
{context}"""

    answer = _call_llm(system, user)
    return {
        "answer": f"📄 **Summary — {display_label}** ({norm_subject})\n\n{answer}",
        "sources": [{"chapter": display_label, "subject": norm_subject}],
    }


# ═══════════════════════════════════════════════════════════════════════════════
# NORMAL Q&A
# ═══════════════════════════════════════════════════════════════════════════════

def _build_qa_answer(
    session_id: str, norm_semester: str, norm_subject: str,
    question: str, relevant: list[tuple],
) -> dict:
    """Build and return an LLM answer from retrieved chunks."""
    context_blocks = [
        f"[Source: {m.get('source','?')} | {m.get('chapter','General')}]\n{d}"
        for d, m in relevant
    ]
    context = "\n\n".join(context_blocks)
    history = _chat_history(session_id)

    system = (
        f"You are a strict academic tutor for {norm_subject} ({norm_semester}). "
        "Answer ONLY from the provided context. "
        "Never use outside knowledge. "
        "Never discuss other subjects or semesters."
    )
    user = f"""You are teaching **{norm_subject}** ({norm_semester}).

RULES:
1. Answer ONLY using the Context below — no outside knowledge.
2. If the slides contain bullet points or lists, present them as bullet points.
3. If a concept is only partially covered, say:
   "This topic is not fully covered in the uploaded materials for {norm_subject}."
4. Format in Markdown: use headings, bullet points, and **bold key terms**.
5. Keep paragraphs short (3–4 sentences max).
6. Cite sources inline like: [Source: filename.pdf].
7. Do NOT discuss other subjects or semesters.

Context:
{context}

Chat History:
{history}

Question: {question}"""

    answer = _call_llm(system, user)
    return {
        "answer":  answer,
        "sources": [m for _, m in relevant],
    }


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════

def answer_question(
    session_id: str, semester: str, subject_name: str, question: str
) -> dict:
    if not ds_client:
        return {"answer": "⚠️ DeepSeek API key is not configured.", "sources": []}

    norm_semester = semester.lower().strip()
    norm_subject  = subject_name.strip()

    # ── Step 1: Detect intent ─────────────────────────────────────────────────
    # Q&A must be checked BEFORE quiz because "generate Q&A" contains
    # the word "questions" which could also match the quiz regex.
    is_qna     = bool(_RE_QNA.search(question))
    is_quiz    = bool(_RE_QUIZ.search(question)) and not is_qna
    is_summary = bool(_RE_SUMMARY.search(question))
    chapter    = _detect_chapter(question)

    if is_qna:
        return _build_qna(session_id, norm_semester, norm_subject, chapter, question)

    if is_quiz:
        return _build_quiz(session_id, norm_semester, norm_subject, chapter, question)

    if is_summary:
        return _build_summary(session_id, norm_semester, norm_subject, chapter, question)

    # ── Step 2: Normal RAG — search current subject ───────────────────────────
    embedding = embedder.encode(question).tolist()

    docs, metas, dists = _vector_query(
        embedding, n=TOP_K,
        where={"$and": [{"semester": norm_semester}, {"subject": norm_subject}]},
    )
    relevant = _filter_by_relevance(docs, metas, dists)
    if relevant:
        return _build_qa_answer(session_id, norm_semester, norm_subject, question, relevant)

    # ── Step 3: Search other subjects in same semester ────────────────────────
    docs, metas, dists = _vector_query(
        embedding, n=TOP_K, where={"semester": norm_semester}
    )
    hits = _filter_by_relevance(docs, metas, dists, exclude_subject=norm_subject)
    if hits:
        subjects = sorted(set(m.get("subject", "") for _, m in hits))
        subjects_md = "\n".join(f"- **{s}**" for s in subjects)
        return {
            "answer": (
                f"This topic is **not covered** in **{subject_name}**.\n\n"
                f"I found related content in these subjects under **{semester}**:\n\n"
                f"{subjects_md}\n\n"
                "Please switch to that subject and ask again."
            ),
            "sources": [],
        }

    # ── Step 4: Search other semesters ───────────────────────────────────────
    docs, metas, dists = _vector_query(embedding, n=TOP_K)
    hits = _filter_by_relevance(docs, metas, dists, exclude_semester=norm_semester)
    if hits:
        found: dict[str, set] = {}
        for _, m in hits:
            sem = m.get("semester", "")
            sub = m.get("subject",  "")
            if sem and sub:
                found.setdefault(sem, set()).add(sub)

        lines = [
            f"- **{sem.title()}** → " + ", ".join(f"**{s}**" for s in sorted(subs))
            for sem, subs in sorted(found.items())
        ]
        return {
            "answer": (
                f"This topic is **not part of {subject_name}** in **{semester}**.\n\n"
                "I found related content in a different semester:\n\n"
                + "\n".join(lines)
                + "\n\nPlease navigate to that semester and subject."
            ),
            "sources": [],
        }

    # ── Step 5: Nothing found anywhere ───────────────────────────────────────
    return {
        "answer": (
            "I don't have any information about this topic.\n"
            "I can only answer questions based on the course materials that have been uploaded."
        ),
        "sources": [],
    }


# ═══════════════════════════════════════════════════════════════════════════════
# RE-INDEX UTILITY
# ═══════════════════════════════════════════════════════════════════════════════

def reindex_subject(semester: str, subject_name: str) -> dict:
    """
    Delete all ChromaDB chunks for a subject and re-index from the SQL Material records.
    Call this after updating the extraction logic to fix bad indexed data.

    Usage (Flask shell or admin route):
        from rag import reindex_subject
        reindex_subject("sem 8", "E-Commerce")
    """
    norm_semester = semester.lower().strip()
    norm_subject  = subject_name.strip()

    existing = collection.get(
        where={"$and": [{"semester": norm_semester}, {"subject": norm_subject}]},
        include=[],
    )
    ids_to_delete = existing.get("ids") or []
    if ids_to_delete:
        collection.delete(ids=ids_to_delete)

    materials = Material.query.filter_by(
        semester=norm_semester, subject_name=norm_subject
    ).all()

    reindexed = []
    skipped   = []

    for mat in materials:
        import os
        file_path = mat.file_path.replace(f"uploaded://", "")

        candidates = [
            os.path.join("uploads", file_path),
            os.path.join("static", "uploads", file_path),
            file_path,
        ]
        file_bytes = None
        for path in candidates:
            if os.path.exists(path):
                with open(path, "rb") as f:
                    file_bytes = f.read()
                break

        if not file_bytes:
            skipped.append(mat.file_name)
            continue

        original_hash = mat.file_hash
        mat.file_hash = "REINDEX_PENDING"
        db.session.commit()

        success = process_and_index_file(
            file_bytes, mat.file_name, semester, subject_name
        )

        if not success:
            mat.file_hash = original_hash
            db.session.commit()
            skipped.append(mat.file_name)
        else:
            reindexed.append(mat.file_name)

    return {
        "reindexed": reindexed,
        "skipped":   skipped,
        "deleted_chunks": len(ids_to_delete),
    }