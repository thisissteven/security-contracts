# Report prompt (reusable)

Paste the block below and fill in the placeholders.

---

Write a concise project report on **<topic>**, saved to **<path>**, and paste the full text in chat.

**Structure.** Follow this outline: **<outline>**. If I have not given one, propose a short outline, show it to me first, and write only after I agree. The outline decides the order and the sections; do not add sections I did not ask for.

**Length and voice.** About 900–1300 words, readable in 5–10 minutes. Continuous prose in a conversational register, as if explaining it to a reader. No analogies. No clipped, telegraphic sentences — compress by tightening sentences, not by dropping content.

**Terminology.** Keep established technical terms (prompt injection, goal hijack, excessive agency, human-in-the-loop, taint tracking, OWASP LLM and agentic lists, etc.). Do not use our own coined vocabulary (invariant, boundary specification, state-transition matrix, residue, effect-scope amplification, declared delta, evidence gap); describe those ideas in ordinary words.

**For a non-expert reader.** Concrete examples. Assume the reader has used a coding agent but is not a git expert: avoid git-internal syntax (`HEAD~1`, "checked out", "dirty", "path"); say commit, file, previous commit, unsaved changes. Keep one vocabulary throughout.

**Diagrams.** Use mermaid (` ```mermaid ` + `flowchart TD`), never ASCII art. Put one diagram directly after the paragraph it illustrates, with a single short lead-in sentence. Labels in plain words, consistent with the prose. Add a diagram only where a flow or a decision is easier to see than to read; do not decorate.

**Reference.** For tone, vocabulary, diagram style and the bilingual pairing, refer to `reports/project-overview.md` and `reports/project-overview.zh.md` when needed. Match them rather than inventing a new register.

**Also.** Save the file, then paste the full text. If asked, produce a Chinese counterpart with the same structure and the same diagrams.
