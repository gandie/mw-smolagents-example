# Build Your Own Database Agent with smolagents

A tiny but powerful example that shows how to build custom agents with [smolagents](https://github.com/huggingface/smolagents), wire in your own tools, and run everything against a mittwald AI Hosting API endpoint (OpenAI-compatible).

If you want to let people "talk to a database in natural language" while staying in control of what the agent can do, this repo is a great starting point.

## Why this example exists

This project demonstrates a practical integration pattern:

- Use a hosted LLM endpoint (mittwald AI Hosting API)
- Add controlled, custom tools to the agent
- Expose business data through read-only SQL access
- Let users ask real-world business questions in plain language

In short: **natural language in, SQL insights out**.

## What is included

- `main.py`
	- Creates a `smolagents.CodeAgent`
	- Connects to an OpenAI-compatible API using environment variables
	- Registers tools:
		- `SQLiteDBTool` (custom tool in this repo)
		- `DuckDuckGoSearchTool`
		- `VisitWebpageTool`
- `create_demo_db.py`
	- Generates a realistic SQLite demo database (`customers` + `bills`)
	- Seeds example data for unpaid/overdue billing scenarios
- `requirements.txt`
	- Minimal dependencies for smolagents + OpenAI-compatible model usage

## Core use case: Talk to your database in natural language

The custom `SQLiteDBTool` allows only `SELECT` queries. This is the key control point:

- Agent can explore and analyze data
- Agent cannot mutate data (`INSERT`, `UPDATE`, `DELETE`, etc. are blocked)
- Database path is fixed in code (`demo_billing.sqlite`) to reduce tampering risk

This pattern is ideal for business exploration use cases such as:

- "Which customer has the most overdue invoices?"
- "What is the total unpaid amount this month?"
- "Show top 5 customers by outstanding balance"

## Quick start (recommended: Python virtualenv)

### 1. Create and activate a virtual environment

From the project root:

```bash
python3 -m venv venv
source venv/bin/activate
```

**Note:** Activation scripts for other shell types are also available, e.g. `fish`:

```fish
. venv/bin/activate.fish
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
OPENAI_API_BASE=https://llm.aihosting.mittwald.de/v1
OPENAI_API_KEY=<your-api-key>
```

The app loads this automatically via `dotenv`.

### 4. Create demo database

```bash
python create_demo_db.py
```

This writes `demo_billing.sqlite` with sample customers and bills.

### 5. Run the agent

```bash
python main.py "Find the customer with the highest unpaid total and explain why"
```

Optional: pick another model ID (default is `Qwen3.8-27B-NVFP4`):

```bash
python main.py --model <your-model-id> "Summarize overdue invoices by customer"
```

Find available models [here](https://developer.mittwald.de/docs/v2/platform/aihosting/models/)

## Example prompts to try

- `python main.py "Which 3 customers have the highest unpaid balances? Return name, email, and total in USD."`
- `python main.py "How many overdue bills exist, and what is their combined value?"`
- `python main.py "List customers created in the last 90 days that already have overdue bills."`
- `python main.py "Explain the billing risk profile based on unpaid vs paid invoices."`

**Note:** Works in german language as well!

### Happy path example

Call agent with task:

```bash
python main.py "Find customer with most unpaid and overdue bills. Give me exact sum of bills to be paid."
```

Check output:

```
╭──────────────────────────────────────────────── New run ─────────────────────────────────────────────────╮
│                                                                                                          │
│ Find customer with most unpaid and overdue bills. Give me exact sum of bills to be paid.                 │
│                                                                                                          │
╰─ OpenAIModel - Qwen3.8-27B-NVFP4 ────────────────────────────────────────────────────────────────────────╯
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ Step 1 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 ─ Executing parsed code: ───────────────────────────────────────────────────────────────────────────────── 
  query = "SELECT name, sql FROM sqlite_master WHERE type='table';"                                         
  print(sqlite_db_tool(query))                                                                              
 ────────────────────────────────────────────────────────────────────────────────────────────────────────── 
Execution logs:
name, sql
customers, CREATE TABLE customers (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT NOT NULL,
        email       TEXT NOT NULL UNIQUE,
        created_at  TEXT NOT NULL
    )
sqlite_sequence, CREATE TABLE sqlite_sequence(name,seq)
bills, CREATE TABLE bills (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id  INTEGER NOT NULL,
        amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
        status       TEXT NOT NULL CHECK (status IN ('paid', 'unpaid', 'overdue')),
        issued_at    TEXT NOT NULL,
        due_at       TEXT NOT NULL,
        paid_at      TEXT,
        FOREIGN KEY (customer_id) REFERENCES customers(id)
    )

Out: None
[Step 1: Duration 3.23 seconds| Input tokens: 2,267 | Output tokens: 241]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ Step 2 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 ─ Executing parsed code: ───────────────────────────────────────────────────────────────────────────────── 
  query = """                                                                                               
  SELECT c.id, c.name, c.email,                                                                             
         COUNT(b.id) AS unpaid_overdue_count,                                                               
         SUM(b.amount_cents) AS unpaid_overdue_sum_cents                                                    
  FROM customers c                                                                                          
  JOIN bills b ON b.customer_id = c.id                                                                      
  WHERE b.status IN ('unpaid','overdue')                                                                    
  GROUP BY c.id, c.name, c.email                                                                            
  ORDER BY unpaid_overdue_sum_cents DESC, unpaid_overdue_count DESC, c.name;                                
  """                                                                                                       
  print(sqlite_db_tool(query))                                                                              
 ────────────────────────────────────────────────────────────────────────────────────────────────────────── 
Execution logs:
id, name, email, unpaid_overdue_count, unpaid_overdue_sum_cents
11, Jordan Davis, jordan.davis5515@example.com, 5, 645557
18, Drew Davis, drew.davis4742@example.com, 3, 459235
14, Cameron Smith, cameron.smith7528@example.com, 2, 435508
5, Sam Davis, sam.davis3812@example.com, 2, 412930
17, Taylor Wright, taylor.wright1140@example.com, 2, 366672
12, Sam Clark, sam.clark1585@example.com, 2, 342253
3, Drew Wright, drew.wright8936@example.com, 2, 304232
13, Reese Moore, reese.moore9892@example.com, 1, 207039
19, Reese Davis, reese.davis1655@example.com, 3, 200125
16, Avery Wilson, avery.wilson5926@example.com, 2, 188982
8, Taylor Lewis, taylor.lewis9655@example.com, 1, 177578
7, Parker King, parker.king8929@example.com, 2, 121664
10, Parker Clark, parker.clark5575@example.com, 2, 110685
1, Drew Johnson, drew.johnson410@example.com, 1, 59070
2, Taylor Davis, taylor.davis2287@example.com, 1, 58993
15, Sam Baker, sam.baker6202@example.com, 2, 52242
4, Quinn Clark, quinn.clark521@example.com, 1, 31529

Out: None
[Step 2: Duration 2.44 seconds| Input tokens: 4,845 | Output tokens: 475]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ Step 3 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 ─ Executing parsed code: ───────────────────────────────────────────────────────────────────────────────── 
  final_answer("Jordan Davis: 645557 cents ($6,455.57)")                                                    
 ────────────────────────────────────────────────────────────────────────────────────────────────────────── 
Final answer: Jordan Davis: 645557 cents ($6,455.57)
[Step 3: Duration 10.14 seconds| Input tokens: 8,198 | Output tokens: 1,347]
```

Agent understands task, explores database and fires queries needed to get the answer. Lovely!

## How the custom tool works

`SQLiteDBTool` is a custom `smolagents.Tool` implementation with a simple but effective safety approach:

- Accepts one argument: `query`
- Validates the query starts with `SELECT`
- Executes against a local SQLite database
- Returns tabular text output to the agent

This gives you a controlled bridge between language reasoning and structured data.

## Why this is a strong template for your own integrations

You can swap the data layer and keep the architecture:

- Replace SQLite with your internal service/API
- Keep strict tool contracts and permission boundaries
- Add domain-specific tools (CRM, ticketing, inventory, billing)
- Reuse the same agent loop and hosted model integration

That means you can quickly build agents that are actually useful in business contexts, not just chat demos.

## Security and control notes

- This demo intentionally blocks non-`SELECT` SQL operations.
- For production, add stronger SQL validation (parser/allowlist), query limits, and row/result caps.
- Consider auditing/logging tool calls and adding tenant-aware access controls.

## Troubleshooting

- `OPENAI_API_BASE` or `OPENAI_API_KEY` missing:
	- Ensure `.env` exists and variable names are exact.
- Model not available:
	- Pass a model ID your mittwald endpoint supports via `--model`.
- Database errors:
	- Recreate demo DB: `python create_demo_db.py`

## Next ideas

- Add SQL query templates for common business questions
- Add schema introspection tool so the agent can discover table structure
- Add output formatting (CSV/JSON/Markdown table)
- Add guardrails for max rows and query timeout

## Common errors

### Missing / bad API token:

```
Error code: 401 - {'error': {'message': 'Authentication error. Please use the correct token.', 'type': 'auth_error', 'param': 'None', 'code': '401'}}
```

Check your `.env` file for proper API token. Check [docs](https://developer.mittwald.de/docs/v2/platform/aihosting/access-and-usage/) on how to get API token.

### Unknown model

```
Error code: 404 - {'error': {'message': 'Got unknown model name.', 'type': 'auth_error', 'param': 'None', 'code': '404'}}
```

Check `model` argument. Available models are listed [here](https://developer.mittwald.de/docs/v2/platform/aihosting/models/).

---

If you are exploring how to build your own AI-powered internal tools, this repo gives you a clear, minimal, and extensible foundation.
