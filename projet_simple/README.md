# A Tool-Using ReAct Agent for Questions over a Drone Database

Final project for **DSAI 582 Agentic AI** (Boğaziçi University), Cécile Allut.

An LLM answers 40 questions about a database of 432 drones. We compare three systems:

| System | What it does |
|---|---|
| `llm_alone` | the LLM answers from memory, without the data |
| `rag` | the 5 most similar rows are pasted into the prompt |
| `react` | a ReAct agent (Thought → Action → Observation) with 4 tools: `search`, `read_record`, `filter_drones`, `calculator` |

## Files
- `agent_drones.ipynb`: all the code (tools, agent, baselines, scoring, evaluation, demo), with saved outputs
- `drones.csv`: 432 drones, 19 columns, sourced from Wikipedia (one source URL per row)
- `questions.json`: 40 questions in 5 categories, with answers computed from the database
- `results.csv`, `results_table.csv`, `accuracy.png`: evaluation results
- `data_building/`: how the database and the questions were built (Wikipedia parsing, 70 curated rows, hand fact-checks of 46 cells)

## Run
Open `agent_drones.ipynb` in Google Colab, add a free Gemini key (https://aistudio.google.com/apikey) as the Colab secret `GEMINI_API_KEY`, upload `drones.csv` and `questions.json` in the Files panel, and run the cells in order. Model: `gemini-flash-lite-latest`, temperature 0.

## AI use
AI assistants helped build the database and write parts of the code and the report; every row keeps its source and samples were checked by hand.
