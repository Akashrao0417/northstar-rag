# NorthStar SOP Assistant — RAG from scratch

Ask a question in plain English, get an answer pulled from NorthStar Logistics' standard
operating procedures (SOPs), with the PDF and page it came from. If the SOPs don't say,
it answers "I don't know" instead of making something up.

```
docs/*.pdf ──load──▶ text ──chunk──▶ ~500-char pieces ──embed──▶ vectors ──store──▶ ChromaDB
                                                                                    │
question ──embed──▶ vector ──search (closest 4 pieces)──────────────────────────────┘
                                   │
                                   ▼
               Claude: "answer ONLY from these pieces, cite them" ──▶ answer + sources
```

## Results

![NorthStar SOP Assistant answering a multi-step dispatch question with citations](assets/demo.jpg)

- **Eval: 12/12.** 10 questions whose answers are in the SOPs: search found the right PDF every
  time and every answer contained the key fact with a citation. 2 trick questions ("vacation
  days", "capital of France"): both correctly answered "I don't know".
- **Multi-step question (screenshot above).** For a 3-hour-late Gold job, it combined rules from
  two SOPs and worked out on its own that 3 hours is past the 2-hour Gold deadline, so the job is
  in SLA breach and goes to the shift manager.

## What I learned

- **Search distance can't spot off-topic questions.** "How many vacation days do employees get?"
  scored 0.57 against the refund SOP, as close as a real refund question. A distance cutoff would
  have let it through; the "answer only from the excerpts" instruction is what stopped a made-up
  answer.
- **Questions that span several topics are where retrieval falls short.** For the Gold question,
  none of the 6 retrieved pieces came from the Refunds SOP, so the answer missed the 25% service
  credit. Next step: split the question into sub-questions and search for each.
- **A bug the 12 simple questions didn't catch.** Harder questions were cut off mid-sentence
  because the answer length limit (400 tokens) was too low. Raised to 1,500.

## Run it (Mac)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then paste your Anthropic API key into .env

python ingest.py            # load, chunk, embed, store (first run downloads an ~80 MB model)
python ask.py "Who has to approve a full refund?"
streamlit run app.py        # the question-box page
```

## Where each step lives

| Step | What it does | File |
|---|---|---|
| 1. Documents | 5 NorthStar SOP PDFs (late delivery, refunds, reassignment, safety, customer updates) | `docs/` |
| 2. Load | PDF → plain text, one record per page | `rag/load.py` |
| 3. Chunk | ~500-character pieces with 100 characters of overlap, never cutting a word | `rag/chunk.py` |
| 4. Embed | Text → vector with `all-MiniLM-L6-v2` (free, runs locally) | `rag/store.py` |
| 5. Store | Vectors saved in ChromaDB under `chroma_db/` | `rag/store.py` |
| 6. Search | Embed the question, return the 4 closest pieces | `rag/search.py` |
| 7. Ask the LLM | Claude Haiku answers only from those pieces and cites them | `rag/answer.py` |
| 8. Screen | Streamlit question box + "what the model saw" panel | `app.py` |
| 9. Test | 10 real questions + 2 trick questions, checked against the PDFs | `eval/` |

## Testing

```bash
pytest                                   # offline plumbing tests, no API key needed
python eval/run_eval.py --retrieval-only # free: does search find the right PDF?
python eval/run_eval.py                  # full check with Claude, saves eval/results.json
```

The eval asks 10 questions whose answers are in the SOPs (e.g. "How much credit does a
Silver customer get for an SLA breach?" → must say 15%) and 2 that aren't ("How many
vacation days do employees get?"), where the only correct answer is "I don't know".

## Cost

Each question sends ~4 short excerpts to Claude Haiku: a tiny fraction of a cent. The
embedding model runs on your laptop and is free.

## Use your own PDFs

```bash
python ingest.py path/to/your/pdfs
```
