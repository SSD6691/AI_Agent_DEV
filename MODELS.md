# Choosing an AI model for Assistant 5

Assistant 5 can use 20 OpenAI models (in the cloud) and 20 Ollama models (on your own computer).
This page says which ones to use and why. The recommendations come from a benchmark run on 21 Dec 2026.

## The short answer

| Use | Recommended model | Why |
|---|---|---|
| **Everyday use (cloud)** | **`gpt-6-luna`** | Answered all 8 test tasks correctly at the lowest cost: about **$0.0002 per question** |
| Cloud, no special handling | `gpt-4o-mini` | Also 8/8, about 40% more expensive |
| **On your computer (4 GB GPU)** | **`qwen3:4b-instruct`** | Free and private; about **10 s per question**, 7/8 (the 8th answer was right but written in words) |
| On your computer, most accurate | `qwen3.5:4b` | 8/8; about 18 s per question; also reads pictures |
| **Describing pictures** | **`qwen3.5:4b`** | Read the total from a test invoice correctly in 47 s |
| Text in scanned pictures | `glm-ocr` | Also correct, but slower here (119 s) |
| **Avoid on small GPUs** | `qwen3:4b` (thinking edition) | Correct, but about **98 s per question**: it writes ~1,100 hidden "thinking" words before each answer |

Choose a model in the web app's sidebar (**🧠 AI model**), on the Admin page (**Models**: defaults for
everyone), or in the terminal with `/model` (see the README, section 2.6).

## How the models were tested

Every model answered the same 8 tasks **through the real assistant**: the same tool selection, file
search and tool loop as in normal use. A task passed only if the answer contained the right result
*and* the right tool was used (or none, where none is needed).

| # | Task | Passed if |
|---|---|---|
| 1 | What is 17% of 2,340? | calculator used, answer 397.8 |
| 2 | What time is it in Tokyo right now? | time tool used, a time given |
| 3 | What is the net pay in my payslip? (a fictional sample payslip) | answer 50,000, taken from the file |
| 4 | 5,000 at 8% a year for 3 years, compounded quarterly | 6,341.21 |
| 5 | Make me a 16-character alphanumeric password | password tool used, a 16-character password given |
| 6 | Solve x² − 5x + 6 = 0 | both roots, 2 and 3 |
| 7 | Explain photosynthesis in two short sentences | a correct explanation (no tool needed) |
| 8 | Return JSON with the city and country for Paris | valid JSON with "France" (used when the assistant learns new tools) |

Prices are OpenAI's official Standard prices (checked 21 Dec 2026). Local models cost nothing to run.

## Cloud models (OpenAI)

| Model | Score | Total tokens (in / out) | Cost for 8 questions | Avg. time |
|---|---|---|---|---|
| **gpt-6-luna** | **8/8** | 12,869 / 349 | **$0.0015** | 3.2 s |
| gpt-4o-mini | 8/8 | 12,088 / 450 | $0.0021 | 2.5 s |
| gpt-5.4-nano | 8/8 | 14,956 / 537 | $0.0037 | 2.1 s |
| gpt-5.4-mini | 8/8 | 12,200 / 377 | $0.0109 | 2.1 s |
| gpt-6.1-terra | 8/8 | 12,815 / 315 | $0.0144 | 2.7 s |

Every candidate got everything right, so **cost decides**. `gpt-6-luna` costs about a tenth as much as
`gpt-6.1-terra` for the same results. The expensive models (gpt-5.1 and up, Sol, Astra, Codex, Pro) were
not benchmarked. At 10–200 times Luna's price they bring no benefit for these everyday tasks, so only
admins can choose them unless an admin allows them for everyone.

**All 20 models work with the assistant's tools.** OpenAI's newer models need special handling, which
the app does automatically (README §3.20):
- Luna, Terra and gpt-5.6-sol need `reasoning_effort="none"` with tools.
- gpt-6.2-sol, both Astra models, Codex and Pro only accept tools through OpenAI's newer Responses API.

## Local models (Ollama) on a GTX 1650 with 4 GB

| Model | Score | Output words generated | Avg. time per question |
|---|---|---|---|
| **qwen3:4b-instruct** | 7/8 ¹ | 530 | **9.5 s** |
| qwen3.5:4b (thinking off) | **8/8** | 709 | 17.6 s |
| qwen3:4b (thinking edition) | 8/8 | 8,841 | 98.2 s |

¹ The payslip answer was correct ("Rupees Fifty Thousand Only") but in words; the test expects the digits.

**What made local models slow, and what fixed it**

| Situation | One simple question |
|---|---|
| Model running on the **CPU** after Ollama updated itself while an old server kept running | 176–280 s (one question timed out) |
| Thinking edition on the GPU | 23–27 s |
| `qwen3.5:4b` with thinking on | 151 s |
| `qwen3.5:4b` with thinking **off** | 2.4 s |
| **`qwen3:4b-instruct`** | **1.1 s** |

A full question in the app takes longer (about 6–20 s with `qwen3:4b-instruct`), because the assistant
sends its instructions and tools and usually runs a tool before answering.

The app now does the following automatically:
- **turns thinking off** where a model allows it;
- **warns** when a model runs on the CPU although there is a GPU, with **Restart Ollama** / `/model restart`;
- **keeps the chosen model loaded** for 30 minutes.

For the best speed, Ollama is set to use flash attention, an 8-bit conversation cache and an 8,192-token
context. These are Windows user environment variables; see the README configuration table.

**Too big for a 4 GB GPU** (they run mostly on the CPU and are very slow): `gemma4`, `mistral`, `llama3.1`,
`qwen2.5:7b`, `deepseek-r1:7b`. **Need more memory than 16 GB:** `gpt-oss:20b`, `qwen3-coder:30b`.
**Cannot use the assistant's tools:** `gemma3`, `gemma2`, `llama3`, `phi3`, `llava`.
**Not chat models** (they turn text into numbers for search): `nomic-embed-text`, `mxbai-embed-large`, `bge-m3`.
On a bigger GPU the same lists apply, except that larger models then fit. The pickers show this for your
own computer.

## Pictures

| Model | Read "INVOICE TOTAL 1890" from a picture | Time |
|---|---|---|
| **qwen3.5:4b** | ✓ "1890" | 47 s |
| glm-ocr | ✓ "LAKEVIEW BAKERY / INVOICE TOTAL 1890" | 119 s |

## Run the benchmark yourself

```powershell
.venv\Scripts\python tests\live\live_model_benchmark.py openai              # about 3 US cents
.venv\Scripts\python tests\live\live_model_benchmark.py ollama              # installed local models
.venv\Scripts\python tests\live\live_model_benchmark.py pictures            # local picture models
.venv\Scripts\python tests\live\live_model_benchmark.py openai gpt-6-luna   # one model
```

Results are saved to `Output_Files/model_benchmark.json`. That file is kept out of git because it
records your computer's details.
