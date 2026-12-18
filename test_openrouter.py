import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")

if not api_key:
    print("API KEY NOT FOUND")
    raise SystemExit

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key
)

try:
    response = client.chat.completions.create(
        model="qwen/qwen3-coder-next",
        messages=[
            {
                "role": "user",
                "content": "Explain how AI can help CivicFix identify and prioritise blocked drainage reports in Ilorin."
            }
        ]
    )

    print("\nOPENROUTER CONNECTION SUCCESSFUL!")
    print(response.choices[0].message.content)

except Exception as e:
    print("\nCONNECTION FAILED:")
    print("Error:", str(e))

    if hasattr(e, "status_code"):
        print("Status Code:", e.status_code)

    if hasattr(e, "response") and e.response is not None:
        print("Full Response:", e.response.text)