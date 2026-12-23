import re
from pathlib import Path

# Paths
ROOT = Path(__file__).resolve().parent
FORMATTED_DIR = ROOT / "formatted_quiz"
MAIN_TEX = ROOT / "main.tex"
SECTIONS_DIR = ROOT / "tex_sections"

# Ensure output dir exists
SECTIONS_DIR.mkdir(exist_ok=True)

# Order of 2027 Edition chapters (Engineering removed, AI & New Tech added)
CHAPTER_ORDER = [
    ("Science", "SCIENCE"),
    ("Technology", "TECHNOLOGY"),
    ("AI_and_New_Tech", r"AI \& NEW TECH"),
    ("Arts", "ARTS"),
    ("Mathematics", "MATHEMATICS"),
]

# Unicode replacements to keep pdflatex 100% happy
UNICODE_MAP = {
    "\u00a0": " ",
    "\u2011": "-",   # non-breaking hyphen
    "\u2013": "--",  # en-dash
    "\u2014": "---", # em-dash
    "\u2212": "-",   # minus sign
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": "``",
    "\u201d": "''",
    "\u2026": "...",
    "\u00d7": r"$\times$",
    "\u00f7": r"$\div$",
    "\u00b0": r"$^\circ$",
    "\u00b2": r"$^2$",
    "\u00b3": r"$^3$",
    "\u2070": r"$^0$",
    "\u00b9": r"$^1$",
    "\u2074": r"$^4$",
    "\u2075": r"$^5$",
    "\u2076": r"$^6$",
    "\u2077": r"$^7$",
    "\u2078": r"$^8$",
    "\u2079": r"$^9$",
    "\u2080": r"$_0$",
    "\u2081": r"$_1$",
    "\u2082": r"$_2$",
    "\u2083": r"$_3$",
    "\u2084": r"$_4$",
    "\u2085": r"$_5$",
    "\u2086": r"$_6$",
    "\u2087": r"$_7$",
    "\u2088": r"$_8$",
    "\u2089": r"$_9$",
    "\u03c0": r"$\pi$",
    "\u03bc": r"$\mu$",
    "\u00b5": r"$\mu$",
    "\u00b7": r"$\cdot$",
    "\u00bc": r"$\frac{1}{4}$",
    "\u03c6": r"$\varphi$",
    "\u1d62": r"$_i$",
    "\u03a3": r"$\Sigma$",
    "\u221a": r"$\sqrt{}$",
    "\u2264": r"$\le$",
    "\u2265": r"$\ge$",
    "\u2260": r"$\ne$",
    "\u2248": r"$\approx$",
    "\u2192": r"$\to$",
    "\u00c9": r"\'E",
    "\u00e9": r"\'e",
    "\u00e8": r"\`e",
    "\u00e1": r"\'a",
    "\u00ed": r"\'i",
    "\u00f3": r"\'o",
    "\u00fa": r"\'u",
    "\u00f1": r"\~n",
    "\u00fc": r"\"u",
    "\u00f6": r"\"o",
    "\u00e4": r"\"a",
    "\u00e7": r"\c{c}",
    "\u0101": r"\={a}",
    "\u012b": r"\={\i}",
    "\u016b": r"\={u}",
    "\u1e63": r"\d{s}",
    "\u1e47": r"\d{n}",
    "\u1e5b": r"\d{r}",
    "\u20b9": "Rs. ",
    "\u20ac": "EUR ",
    "\u00a3": r"\pounds ",
}


def sanitize_latex(text: str) -> str:
    """Escape LaTeX special chars outside $...$ math spans and normalize Unicode."""
    for ch, rep in UNICODE_MAP.items():
        text = text.replace(ch, rep)

    # Escape currency $ (e.g. $100, $7.5 billion) if there's an odd number of unescaped $
    if len(re.findall(r"(?<!\\)\$", text)) % 2 == 1:
        text = re.sub(r"(?<!\\)\$(?=\d)", r"\\$", text)

    # Split on $...$ math mode spans so we don't escape _ or ^ inside math
    parts = re.split(r"(\$[^$]+\$)", text)
    cleaned = []
    for i, part in enumerate(parts):
        if i % 2 == 1:
            # Inside $...$ math: keep as-is
            cleaned.append(part)
        else:
            # Escape &, %, # if not already escaped
            part = re.sub(r"(?<!\\)&", r"\\&", part)
            part = re.sub(r"(?<!\\)%", r"\\%", part)
            part = re.sub(r"(?<!\\)#", r"\\#", part)
            # Escape _ if not already escaped (e.g. fill-in-the-blank ___)
            part = re.sub(r"(?<!\\)_", r"\\_", part)
            cleaned.append(part)
    return "".join(cleaned)


def md_to_latex(md_text: str) -> str:
    """Convert formatted_quiz markdown to enhancedmcq LaTeX blocks."""
    lines = md_text.splitlines()
    out = []
    q_parts = []
    in_mcq = False
    seen_option = False

    def flush_question():
        nonlocal q_parts
        if q_parts:
            out.append(f"\\begin{{enhancedmcq}}{{{' '.join(q_parts)}}}")
            q_parts = []

    for line in lines:
        if re.match(r"^\*\*[^*]+\*\*\s*$", line.strip()):
            continue
        qm = re.match(r"^\s*(\d+)\.\s+(.+)$", line)
        if qm:
            flush_question()
            if in_mcq:
                out.append("\\end{enhancedmcq}")
            q_parts = [sanitize_latex(qm.group(2).strip())]
            in_mcq = True
            seen_option = False
            continue
        opt = re.match(r"^\s*([A-Za-z])\)\s+(.+)$", line)
        if opt:
            flush_question()
            seen_option = True
            opt_text = sanitize_latex(opt.group(2).strip())
            out.append(f"\\item {opt_text}")
            continue
        stripped = line.strip()
        if stripped:
            if in_mcq and not seen_option:
                q_parts.append(sanitize_latex(stripped))
            else:
                out.append(sanitize_latex(stripped))
        elif in_mcq and seen_option:
            out.append("")
    flush_question()
    if in_mcq:
        out.append("\\end{enhancedmcq}")
    return "\n".join(out)


def answers_md_to_latex(md_text: str) -> str:
    """Convert formatted_quiz *_answers.md to \\answerkey LaTeX."""
    lines = md_text.splitlines()
    out = ["\\answerkey"]
    for line in lines:
        if line.strip().upper().startswith("**ANSWER"):
            continue
        m = re.match(r"^\s*(\d+)\.\s*([a-zA-Z])\)[\s-]*(.+)$", line)
        if m:
            letter = m.group(2).strip()
            answer_text = sanitize_latex(m.group(3).strip())
            out.append(f"\\answer{{{letter}}} {answer_text}")
    out.append("\\endanswerkey")
    return "\n".join(out)


def convert_md_file(md_path: Path, prefix: str) -> Path:
    tex_path = SECTIONS_DIR / f"{prefix}_{md_path.stem}.tex"
    md_content = md_path.read_text(encoding="utf-8")
    if md_path.stem.endswith("_answers") or "ANSWER KEY" in md_content[:100].upper():
        latex_content = answers_md_to_latex(md_content)
    else:
        latex_content = md_to_latex(md_content)
    tex_path.write_text(latex_content, encoding="utf-8")
    return tex_path


def gather_chapter_structure():
    chapters = []
    for folder_name, display in CHAPTER_ORDER:
        folder = FORMATTED_DIR / folder_name
        if not folder.exists():
            continue
        quizzes = []
        for md_file in sorted(folder.glob("*.md")):
            if md_file.name.endswith("_answers.md"):
                continue
            answer_file = md_file.with_name(md_file.stem + "_answers.md")
            quizzes.append((folder_name.lower(), md_file, answer_file if answer_file.exists() else None))
        chapters.append((display, quizzes))
    return chapters


def format_section_title(stem: str) -> str:
    title = stem.replace("_", " ").title()
    replacements = {
        "Ai ": "AI ",
        " Ai": " AI",
        "Llms": "LLMs",
        "Xr": "XR",
        "Web3": "Web3",
        "Indias": "India's",
        "Di ": "DI ",
    }
    for k, v in replacements.items():
        title = title.replace(k, v)
    return title


def build_sections():
    chapter_data = gather_chapter_structure()
    tex_entries = []
    for chap_title, quizzes in chapter_data:
        tex_entries.append(f"\\chapter{{{chap_title}}}")
        for prefix, quiz_md, ans_md in quizzes:
            quiz_tex = convert_md_file(quiz_md, prefix)
            tex_entries.append("\\setcounter{totalcounter}{1}")
            tex_entries.append(f"\\newsection{{{format_section_title(quiz_md.stem)}}}")
            tex_entries.append(f"\\input{{{quiz_tex.relative_to(ROOT)}}}")
            if ans_md:
                ans_tex = convert_md_file(ans_md, prefix)
                tex_entries.append(f"\\input{{{ans_tex.relative_to(ROOT)}}}")
    return "\n\n".join(tex_entries)


def rebuild_main_tex():
    content = MAIN_TEX.read_text(encoding="utf-8")
    pre, sep, _rest = content.partition("\\mainmatter")
    if not sep:
        raise ValueError("main.tex missing \\mainmatter marker")
    new_body = build_sections()
    new_content = f"{pre}\\mainmatter\n\n{new_body}\n\n\\end{{document}}\n"
    MAIN_TEX.write_text(new_content, encoding="utf-8")
    print("main.tex rebuilt successfully.")


if __name__ == "__main__":
    rebuild_main_tex()
