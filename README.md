# rag-chunking-benchmark

How you cut documents into chunks decides what a RAG system can find. This repo measures that choice instead of guessing: it runs nine chunking strategies over the same corpus and the same labelled questions, and reports retrieval quality, how many tokens each strategy sends to the model, what that costs, and which strategy wins.

Everything runs offline in a second or two. No API keys, no model downloads, no third-party packages.

## The problem

Most RAG pipelines pick a chunk size once ("512 tokens, 50 overlap") and never check it. Bad chunking fails quietly:

- **Cut facts:** a fixed-size window splits "The Team plan costs $40 per seat per month" in half, so no chunk contains the answer and retrieval can never get it right.
- **Too small:** one-sentence chunks rank well for simple lookups but lose the second fact a multi-part question needs.
- **Too big:** large chunks dilute the match and every retrieved chunk is paid for on every query.

This benchmark puts numbers on all three.

## How it works

1. **Corpus:** eight help-centre pages for a fictional analytics product (`ragbench/data/corpus`), about 2,400 words with headings, numbers and policies.
2. **Labelled questions:** 52 paraphrased questions in `ragbench/data/questions.jsonl`. Each one names the exact text fragment(s) that answer it. Ten are multi-part and need two facts.
3. **Chunk** each document with every strategy, keeping exact character offsets.
4. **Retrieve** with BM25 (the ranking used by Elasticsearch and OpenSearch), top 10 per question.
5. **Score:** a question is answered at rank *r* when the top *r* chunks together contain every evidence fragment in full.
6. **Analyze:** rank strategies, find the Pareto front (best recall for each context size) and write the findings in plain sentences.

### Strategies

| name | what it does |
|---|---|
| `fixed-48`, `fixed-96`, `fixed-192` | cut every N tokens, ignoring sentences |
| `fixed-96-overlap-24` | same, repeating the last 24 tokens of each chunk |
| `sentence-96` | pack whole sentences up to 96 tokens |
| `sentence-96-overlap-1` | same, repeating the last sentence in the next chunk |
| `recursive-96` | split on headings, then paragraphs, lines, sentences, words (like LangChain's `RecursiveCharacterTextSplitter`) and merge small pieces back |
| `semantic-96` | break where the topic shifts between neighbouring sentences (lexical similarity stands in for embeddings), minimum 32 tokens |
| `recursive-96+headers` | recursive chunks, with the page title and section heading added to the *search* text only |

### Metrics

- **recall@k:** share of questions fully answered by the top k chunks (k = 3 by default)
- **multi-part@k:** recall@k on the questions that need two facts
- **MRR:** mean reciprocal rank, 1.0 means the answer is always the first chunk
- **context tokens:** tokens sent to the model per question (the top k chunks)
- **$ per 1k queries:** context tokens at an assumed $3 per million input tokens (change with `--price`)
- **split answers:** questions where a needed fact was cut across a chunk boundary, so no retrieval could ever answer them

## Run it

```bash
git clone https://github.com/Adharsha07/rag-chunking-benchmark
cd rag-chunking-benchmark
python -m ragbench run              # table + winner analysis
python -m ragbench run --k 5        # pass 5 chunks to the model instead of 3
python -m ragbench run --json       # machine-readable results
python -m ragbench chunks fixed-48 billing   # see where one strategy cuts a page
```

Tests:

```bash
pip install -e ".[dev]"
pytest
```

## Demo output

```text
| strategy | chunks | avg tokens | recall@1 | recall@3 | multi-part@3 | MRR | context tokens | $ per 1k queries | split answers |
|---|---|---|---|---|---|---|---|---|---|
| sentence-96-overlap-1 | 39 | 83 | 90% | 100% | 100% | 0.95 | 254 | 0.76 | 0 |
| fixed-96-overlap-24 | 40 | 89 | 88% | 100% | 100% | 0.94 | 274 | 0.82 | 0 |
| recursive-96 | 57 | 49 | 92% | 98% | 100% | 0.96 | 149 | 0.45 | 0 |
| recursive-96+headers | 57 | 49 | 90% | 98% | 100% | 0.95 | 150 | 0.45 | 0 |
| sentence-96 | 36 | 78 | 85% | 98% | 100% | 0.92 | 250 | 0.75 | 0 |
| fixed-192 | 16 | 175 | 92% | 96% | 89% | 0.94 | 498 | 1.49 | 2 |
| semantic-96 | 65 | 43 | 88% | 96% | 89% | 0.93 | 135 | 0.41 | 0 |
| fixed-96 | 32 | 87 | 85% | 94% | 89% | 0.89 | 266 | 0.80 | 3 |
| fixed-48 | 62 | 45 | 73% | 85% | 89% | 0.78 | 140 | 0.42 | 7 |

Winner: sentence-96-overlap-1
Best value: semantic-96
Pareto front (recall vs context): semantic-96, recursive-96, sentence-96-overlap-1

- sentence-96-overlap-1 has the best recall@3 (100%) with 254 context tokens per query.
- semantic-96 is within 5% of that recall (96%) and sends 47% fewer tokens, so it is the best value.
- fixed-48 cut a needed fact in half for 7 questions, so no retrieval could answer them.
- Overlap changed recall@3 by +6% (fixed-96 94% -> fixed-96-overlap-24 100%).
- Adding the title and heading to the index changed recall@3 by +0% (recursive-96 98% -> recursive-96+headers 98%).
- semantic-96 has the smallest chunks (43 tokens) and answers 89% of multi-part questions, versus 100% for the winner.
```

### What the numbers say

- **Never cut sentences.** Every sentence-aware strategy has zero split answers. `fixed-48` cut a needed fact for 7 of 52 questions, which caps its recall no matter how good the retriever is.
- **Overlap is a patch for fixed windows.** It lifted `fixed-96` from 94% to 100%, at the price of a bigger index and more tokens per query.
- **Respecting structure is the best deal.** `recursive-96` reaches 98% recall with about 150 context tokens per query, roughly 40% fewer than the sentence and fixed strategies with similar recall.
- **Small chunks hurt multi-part questions.** `semantic-96` and `fixed-48` drop to 89% when two facts are needed, because the second fact falls outside the top 3.
- **Bigger is not safer.** `fixed-192` sends twice the tokens of the winner and still scores lower.
- **Header enrichment did nothing here**, because these questions already share words with their answers. It tends to help when chunks use pronouns ("it", "the header") instead of the topic word. That is a real result: measure before you add a technique.

The analysis picks a **winner** (highest recall, then MRR, then fewest tokens) and a **best value** pick: the cheapest strategy within 5 points of the winner's recall, because context tokens are paid on every query.

## How this maps to real tools

| here | in production |
|---|---|
| `FixedSizeChunker` | LangChain `CharacterTextSplitter` / `TokenTextSplitter`, LlamaIndex `TokenTextSplitter` |
| `SentenceChunker` | LlamaIndex `SentenceSplitter`, NLTK or spaCy sentence splitting |
| `RecursiveChunker` | LangChain `RecursiveCharacterTextSplitter`, `MarkdownHeaderTextSplitter` |
| `SemanticChunker` | LangChain experimental `SemanticChunker`, LlamaIndex `SemanticSplitterNodeParser` (with real embeddings) |
| `HeaderEnriched` | "contextual chunk headers", Anthropic's contextual retrieval |
| `BM25` | Elasticsearch / OpenSearch, `rank_bm25`; swap for a vector store (pgvector, Pinecone, Snowflake Cortex Search) to test embeddings |
| evidence-fragment labels | RAGAS context recall, TruLens context relevance |

To benchmark your own documents, drop `.md` files into a folder and write a `questions.jsonl` with `id`, `doc`, `question` and `evidence` (a string, or a list for multi-part questions), then call `run_benchmark(corpus=load_corpus(path), questions=load_questions(file))`.

## Project layout

```text
ragbench/
  text.py        tokenizing, sentence splitting, search terms
  chunkers.py    the chunking strategies
  retriever.py   BM25
  metrics.py     evidence matching, recall@k, MRR
  benchmark.py   runs strategies, ranks them, Pareto front, findings
  cli.py         python -m ragbench
  data/          corpus and labelled questions
tests/           98 tests
```

## Limits

- BM25 stands in for embedding search. Cut facts and diluted chunks hurt both, so the ranking of strategies usually carries over, but run it with your own retriever before deciding.
- Tokens come from a simple regex, not a model tokenizer. Relative sizes are what matter.
- The corpus is small and clean. Real documents with tables and code blocks need their own separators.
