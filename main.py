import argparse

from smolagents import OpenAIServerModel
from smolagents import CodeAgent
from smolagents import Tool

import sqlite3

import os
import dotenv
dotenv.load_dotenv()

class SQLiteDBTool(Tool):
    '''
    SQLite database tool for executing read-only SELECT queries.
    Meta-data is encoded in class variables. Tool body goes to
    forward method.
    '''

    name = "sqlite_db_tool"
    description = """
    This is the sqlite database tool.
    It allows to check sqlite database with SQL queries.
    Only SELECT is allowed, this is read-only."""
    inputs = {
        "query": {
            "type": "string",
            "description": "The SQL query to execute on the sqlite database (only SELECT is allowed, this is read-only).",
        }
    }
    output_type = "string"

    def forward(self, query: str):
        '''
        Main tool body:
        - Fail early and loud on faulty input
        - Run the actual tool
        - Format and return the results as a string
        '''

        # block anything but SELECT, this ensures read-only access
        # remember to pass back advice to agent to avoid multiple
        # attempts with non-SELECT queries
        # agent might STILL try to inject malicious SQL
        # but this simple check prevents most accidental damage
        if not query.strip().lower().startswith("select"):
            return "Only SELECT queries are allowed."

        # core: fire query against database. database hardcoded to
        # avoid agent tampering with database path
        with sqlite3.connect('demo_billing.sqlite') as conn:
            cur = conn.cursor()
            cur.execute(query)
            rows = cur.fetchall()
            cols = [d[0] for d in cur.description] if cur.description else []

        # result formatting
        lines = [", ".join(cols)] if cols else []
        lines += [", ".join(map(str, r)) for r in rows]  # NO limit!
        return "\n".join(lines) if lines else "No results."


def cli_args():
    parser = argparse.ArgumentParser("My little agent")
    parser.add_argument(
        '-m',
        '--model',
        help='Model on OpenAI provider to use',
        default="Qwen3.8-27B-NVFP4",
    )
    parser.add_argument(
        'prompt',
        help='Task prompt for agent',
    )
    args = parser.parse_args()
    return args


def main(args):

    model = OpenAIServerModel(
        model_id=args.model,
        api_base=os.environ.get("OPENAI_API_BASE"),
        api_key=os.environ.get("OPENAI_API_KEY"),
    )

    agent = CodeAgent(
        tools=[
            SQLiteDBTool(),
        ],
        model=model,
    )

    agent.run(args.prompt)

if __name__ == '__main__':
    args = cli_args()
    main(args)