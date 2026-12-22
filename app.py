import json
from urllib.parse import urlparse
import requests
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI()

ALLOWED_HOSTS = {"jsonplaceholder.typicode.com"}

# 1. Raw JSON Schema for the tool (function calling)
TOOLS = [
    {
        "type": "function",
        "name": "fetch_users",
        "description": "Fetch JSON user records from an allowlisted HTTPS URL.",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Target URL, e.g. https://jsonplaceholder.typicode.com/users",
                }
            },
            "required": ["url"],
            "additionalProperties": False,
        },
    }
]

# 2. Raw JSON Schema for the final structured analysis output
ANALYSIS_FORMAT = {
    "type": "json_schema",
    "name": "users_analysis",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "total_users": {"type": "integer"},
            "email_domains": {
                "type": "array",
                "items": {"type": "string"},
            },
            "cities": {
                "type": "array",
                "items": {"type": "string"},
            },
            "companies": {
                "type": "array",
                "items": {"type": "string"},
            },
            "key_observations": {
                "type": "array",
                "items": {"type": "string"},
            },
        },
        "required": [
            "total_users",
            "email_domains",
            "cities",
            "companies",
            "key_observations",
        ],
        "additionalProperties": False,
    },
}


def fetch_users(url: str) -> dict:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError(f"URL not allowed: {url}")

    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    users = resp.json()
    return {"count": len(users), "users": users}


def analyze_users_url(url: str) -> dict:
    input_items = [
        {
            "role": "user",
            "content": (
                f"Fetch the users from {url} using `fetch_users` and analyze "
                "user count, email domains, cities, companies, and notable patterns."
            ),
        }
    ]

    # Step A: Let the model decide to call fetch_users
    response = client.responses.create(
        model="gpt-4o-mini",
        input=input_items,
        tools=TOOLS,
    )

    # Step B: Execute any requested function calls and return outputs
    tool_outputs = []
    for item in response.output:
        if item.type == "function_call" and item.name == "fetch_users":
            args = json.loads(item.arguments)
            result = fetch_users(args["url"])
            tool_outputs.append(
                {
                    "type": "function_call_output",
                    "call_id": item.call_id,
                    "output": json.dumps(result),
                }
            )

    # Step C: Send tool results back + enforce the raw JSON Schema on the final analysis
    if tool_outputs:
        response = client.responses.create(
            model="gpt-4o-mini",
            previous_response_id=response.id,
            input=tool_outputs,
            tools=TOOLS,
            text={"format": ANALYSIS_FORMAT},
        )

    return json.loads(response.output_text)


if __name__ == "__main__":
    report = analyze_users_url("https://jsonplaceholder.typicode.com/users")
    print(json.dumps(report, indent=2))