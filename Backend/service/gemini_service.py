
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("NVIDIA_API_KEY")

if not api_key:
    raise ValueError("NVIDIA_API_KEY is missing from .env")

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=api_key,
    timeout=90.0
)

MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"


def generate_ai_insights(prompt):
    try:
        print("Sending request to NVIDIA...")
        print("Prompt length:", len(prompt))

        completion = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.6,
            max_tokens=4096,
            stream=False,
            reasoning_effort="none"
        )

        print("NVIDIA response received!")

        answer = completion.choices[0].message.content

        if not answer:
            raise ValueError("NVIDIA returned an empty response")

        return answer

    except Exception as e:
        print("NVIDIA API ERROR:", repr(e))
        raise
