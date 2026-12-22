# URL Analyser

A Python script that uses the **OpenAI Responses API** (`gpt-4o-mini`) with **function calling** and **strict Structured Outputs** to fetch JSON user records from a URL and produce a schema-validated analysis report.

## Project Structure

```text
url_analyser/
├── app.py      # Main script: schemas, HTTP fetcher, and OpenAI orchestration
├── .env        # Local environment variables (e.g., OPENAI_API_KEY) — do not commit
└── README.md   # Architecture, code explanation, and setup instructions
```

## Code Architecture

[app.py](app.py) runs a simple three-step flow inside `analyze_users_url()`:

```mermaid
flowchart LR
    A["Target URL"] --> B["Step A: OpenAI picks fetch_users"]
    B --> C["Step B: fetch_users gets JSON"]
    C --> D["Step C: OpenAI analyzes data"]
    D --> E["Structured JSON Report"]
```

1. **Step A** — Sends the URL and `TOOLS` schema to OpenAI (`gpt-4o-mini`); the model requests `fetch_users`.
2. **Step B** — Calls `fetch_users(url)` locally with `requests.get()` to download the JSON records.
3. **Step C** — Sends the fetched data back to OpenAI with `ANALYSIS_FORMAT` to return a structured JSON report.

### Key Components

| Component | Location | Role |
| --- | --- | --- |
| `load_dotenv()` / `client` | `app.py:6-7` | Loads `.env` and initializes the OpenAI client. |
| `TOOLS` | `app.py:10-28` | Tool schema for `fetch_users`. |
| `ANALYSIS_FORMAT` | `app.py:31-64` | Output JSON schema (`users_analysis`). |
| `fetch_users(url)` | `app.py:67-71` | Fetches JSON from the URL (15s timeout). |
| `analyze_users_url(url)` | `app.py:74-117` | Runs Steps A → B → C and parses the JSON output. |
| `__main__` block | `app.py:120-122` | Runs the default URL and prints the result. |

## Detailed Code Explanation

### 1. Imports and Client Setup
- Uses `json` for serialization/parsing, `requests` for HTTP calls, `dotenv.load_dotenv` to load `.env`, and `openai.OpenAI` for API access.
- `load_dotenv()` loads variables from a local `.env` file before `client = OpenAI()` reads `OPENAI_API_KEY`.

### 2. Raw JSON Schemas (`TOOLS` and `ANALYSIS_FORMAT`)
Instead of Pydantic models, the script defines raw JSON Schemas directly with `strict: True` and `additionalProperties: False`:

- **`TOOLS`** defines a single function tool named `fetch_users` taking one required string argument: `url`.
- **`ANALYSIS_FORMAT`** constrains the final model output (`type: "json_schema"`, `name: "users_analysis"`) to an object containing exactly these required fields:
  - `total_users` (`integer`)
  - `email_domains` (`array` of `string`)
  - `cities` (`array` of `string`)
  - `companies` (`array` of `string`)
  - `key_observations` (`array` of `string`)

### 3. Data Fetching (`fetch_users`)
1. Performs `requests.get(url, timeout=15)` and calls `resp.raise_for_status()` to fail on HTTP error responses.
2. Parses the response body as JSON and returns `{"count": len(users), "users": users}`.

### 4. Orchestration (`analyze_users_url`)
- **Step A**: Sends the user prompt and `TOOLS` definition to `gpt-4o-mini` via `client.responses.create`, letting the model emit a `fetch_users` tool call.
- **Step B**: Iterates through `response.output`, finds `function_call` items targeting `fetch_users`, parses `item.arguments`, executes `fetch_users(args["url"])`, and builds `function_call_output` payloads tied to each `item.call_id`.
- **Step C**: When `tool_outputs` is non-empty, makes a follow-up `client.responses.create` call chained with `previous_response_id=response.id`, passing `tool_outputs`, `tools=TOOLS`, and `text={"format": ANALYSIS_FORMAT}`.
- Parses and returns `json.loads(response.output_text)`.

### 5. Notes & Current Limitations
- **Single tool-call turn**: Step B handles one batch of `function_call` items rather than looping over multiple sequential tool calls.
- **Fallback when no tool call occurs**: If `tool_outputs` is empty, Step C is skipped and `json.loads(response.output_text)` runs on an unconstrained response, which can raise `json.JSONDecodeError`.
- **No URL allowlist / payload validation**: `fetch_users` accepts any URL supported by `requests` (HTTP/HTTPS), which introduces SSRF risk if exposed to untrusted input, and assumes the response JSON is a sequence supporting `len(users)`.
- **No dependency manifest**: Install packages manually (`openai`, `requests`, `python-dotenv`).

## Steps to Initiate and Run the Code

### Prerequisites
- **Python 3** (3.9+ recommended)
- An **OpenAI API key** with access to the Responses API and `gpt-4o-mini`
- Outbound HTTPS access to the OpenAI API and `jsonplaceholder.typicode.com`

### 1. Navigate to the Project Directory
```powershell
cd d:\lucknow\url_analyser
```

### 2. Create and Activate a Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux (Bash/Zsh):**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install openai requests python-dotenv
```

### 4. Configure the OpenAI API Key
Create a `.env` file in the project root (recommended; loaded automatically by `load_dotenv()`):
```env
OPENAI_API_KEY=your-api-key-here
```

Or set the environment variable directly in your shell:

**Windows (PowerShell):**
```powershell
$env:OPENAI_API_KEY = "your-api-key-here"
```

**Windows (Command Prompt):**
```cmd
set OPENAI_API_KEY=your-api-key-here
```

**macOS / Linux (Bash/Zsh):**
```bash
export OPENAI_API_KEY="your-api-key-here"
```

### 5. Run the Script
```bash
python app.py
```

By default, `app.py` analyzes `https://jsonplaceholder.typicode.com/users` and prints JSON conforming to `ANALYSIS_FORMAT`:

```json
{
  "total_users": 0,
  "email_domains": ["example.com"],
  "cities": ["City Name"],
  "companies": ["Company Name"],
  "key_observations": ["Summary observation"]
}
```
*(Illustrative shape matching `ANALYSIS_FORMAT`; actual values come from the fetched dataset and model output.)*

## Customizing the Target URL

Update the URL passed to `analyze_users_url(...)` in the `if __name__ == "__main__":` block, or import `analyze_users_url` from another module:
```python
from app import analyze_users_url

report = analyze_users_url("https://jsonplaceholder.typicode.com/users")
```
