# AI Job Application Assistant

I built this because I kept writing the same cover letter and adjusting it manually for every role. It felt like exactly the kind of repetitive, structured task an LLM should be able to handle better than I was handling it. So I wired up a small Streamlit app: paste a job description, upload my CV, and get a match score, a skills gap, and a tailored cover letter back.

It's a portfolio project, so the interesting part isn't the UI — it's the prompt engineering underneath.

## How it works

The app makes two separate LLM calls, not one.

The first call does the analysis: match score, score reasoning, skills present, skills missing, and the top five requirements from the job description. The model is told to return JSON, and the Groq API's JSON mode is turned on so I get back a parseable object instead of "Sure, here's the analysis: ```json ...```". I still parse it defensively because JSON mode guarantees valid JSON, not the right shape of JSON.

The second call writes the cover letter as plain text, with its own system prompt that bans a specific list of words I find irritating (passionate, leverage, synergy, dynamic, excited to) and pushes for concrete examples taken only from the CV.

I tried doing both in a single prompt early on. It worked, sort of, but the cover letter got worse — the model would hedge or recycle phrases from the analysis. Splitting them gave noticeably better letters, made each prompt easier to debug, and meant a JSON parse failure didn't kill the cover letter and vice versa.

## Features

- Paste a job description, upload a CV PDF, get results
- Match score from 0-100 with a one-sentence reason
- Skills gap split into "skills you have" and "skills you're missing"
- A 3-4 paragraph cover letter, copy button included
- Errors surface as readable messages, not stack traces

## Tech stack

- Python
- Streamlit (UI)
- Groq API, Llama 3.3 70B (`llama-3.3-70b-versatile`)
- pdfplumber (PDF text extraction)
- python-dotenv (API key loading)

## How to run

```bash
git clone <this-repo>
cd "AI Job Application Assistant"

python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt

cp .env.example .env
# open .env and paste your Groq key (get one free at https://console.groq.com)

streamlit run app.py
```

The app opens in your browser at http://localhost:8501.

## What I learned

The gap between "an LLM can do this" and "an LLM does this reliably" is mostly prompt engineering and defensive parsing. Without JSON mode and a strict schema, the analysis call returned valid-looking output that broke in subtle ways every fifth or sixth run — wrong field names, scores returned as strings, lists wrapped in extra objects. Tightening the system prompt and validating every field after parsing fixed almost all of it.

The cover letter prompt taught me that telling a model what *not* to do is sometimes more effective than telling it what to do. Adding a banned-words list changed the tone more than three rounds of "be more direct" ever did.

Splitting the work into two calls cost me a couple of seconds per run and saved me hours of debugging. Worth it.

And one obvious thing in retrospect: temperature matters. The analysis runs at 0.2 because I want the score to be roughly the same if I run it twice. The cover letter runs at 0.6 because identical letters across two runs would feel mechanical.
