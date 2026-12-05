import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from assistant.llm_client import call_llm

if __name__ == "__main__":
    result = call_llm("Reply with exactly one word.", "Say hello.")
    print("LLM call OK")
    print("Response:", result.text)
    print(
        "Tokens:",
        result.prompt_tokens,
        "prompt /",
        result.completion_tokens,
        "completion",
    )
