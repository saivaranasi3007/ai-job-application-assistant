import json

import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv

from parser import extract_cv_text, PDFParseError
from llm import analyse, write_cover_letter, LLMError


load_dotenv()


st.set_page_config(
    page_title="Job Application Assistant",
    page_icon=None,
    layout="centered",
)


def score_colour(score: int) -> str:
    if score >= 70:
        return "#1a8754"  # green
    if score >= 50:
        return "#b8860b"  # amber
    return "#c0392b"      # red


def render_score(score: int, reasoning: str) -> None:
    colour = score_colour(score)
    st.markdown(
        f"""
        <div style="text-align:center;padding:1.5rem 0;">
          <div style="font-size:5rem;font-weight:700;line-height:1;color:{colour};">
            {score}
          </div>
          <div style="font-size:0.95rem;color:#555;margin-top:0.25rem;">
            out of 100
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.write(reasoning)


def render_skills_gap(present: list[str], missing: list[str]) -> None:
    left, right = st.columns(2)
    with left:
        st.subheader("Skills you have")
        if present:
            for skill in present:
                st.markdown(f"- {skill}")
        else:
            st.caption("Nothing matched directly.")
    with right:
        st.subheader("Skills you're missing")
        if missing:
            for skill in missing:
                st.markdown(f"- {skill}")
        else:
            st.caption("No clear gaps.")


def render_cover_letter(letter: str) -> None:
    st.text_area(
        label="Cover letter",
        value=letter,
        height=420,
        label_visibility="collapsed",
    )

    # The button + script live inside a components.html iframe so the
    # script actually executes (st.markdown strips <script> tags) and
    # stays isolated from the text area above it.
    # json.dumps gives us a safely-escaped JS string literal for any
    # input — handles backticks, backslashes, dollar signs, newlines.
    payload = json.dumps(letter)
    components.html(
        f"""
        <button id="copy-letter-btn"
                style="padding:0.5rem 1rem;border:1px solid #ccc;border-radius:6px;
                       background:#fff;cursor:pointer;font-size:0.9rem;
                       font-family:inherit;">
          Copy cover letter
        </button>
        <script>
          const letterText = {payload};
          const btn = document.getElementById("copy-letter-btn");
          btn.addEventListener("click", async () => {{
            try {{
              await navigator.clipboard.writeText(letterText);
              btn.innerText = "Copied";
              setTimeout(() => {{ btn.innerText = "Copy cover letter"; }}, 1500);
            }} catch (e) {{
              btn.innerText = "Copy failed — select and copy manually";
            }}
          }});
        </script>
        """,
        height=50,
    )


def main() -> None:
    st.title("Job Application Assistant")
    st.caption(
        "Paste a job description, upload your CV, and get a match score, "
        "skills gap, and tailored cover letter."
    )

    job_description = st.text_area(
        "Job description",
        height=220,
        placeholder="Paste the full job description here.",
    )

    cv_file = st.file_uploader("Your CV (PDF)", type=["pdf"])

    submitted = st.button("Analyse application", type="primary")

    if not submitted:
        return

    if not job_description.strip():
        st.warning("Add a job description first.")
        return
    if cv_file is None:
        st.warning("Upload your CV as a PDF.")
        return

    try:
        cv_text = extract_cv_text(cv_file)
    except PDFParseError as e:
        st.error(str(e))
        return

    with st.spinner("Analysing — this takes about 10-20 seconds..."):
        try:
            analysis = analyse(job_description, cv_text)
            letter = write_cover_letter(job_description, cv_text)
        except LLMError as e:
            st.error(str(e))
            return
        except Exception as e:  # network errors, unexpected failures
            st.error(f"Something went wrong: {e}")
            return

    st.divider()
    st.header("Match score")
    render_score(analysis.match_score, analysis.score_reasoning)

    if analysis.key_requirements:
        with st.expander("Top requirements pulled from the job description"):
            for req in analysis.key_requirements:
                st.markdown(f"- {req}")

    st.divider()
    st.header("Skills gap")
    render_skills_gap(analysis.skills_present, analysis.skills_missing)

    st.divider()
    st.header("Cover letter")
    render_cover_letter(letter)


if __name__ == "__main__":
    main()
