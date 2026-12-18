import os
import base64
import mimetypes
from pathlib import Path

from openai import OpenAI
from dotenv import load_dotenv


# Load environment variables
load_dotenv()

# OpenRouter configuration
API_KEY = os.getenv("OPENROUTER_API_KEY")

MODEL = "qwen/qwen3-coder-next"

client = None

if API_KEY:
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=API_KEY,
        timeout=45.0,
        max_retries=1
    )


def analyze_image(image_path, category, description):

    """
    Analyse an uploaded CivicFix photograph.

    Returns an AI-generated assessment where supported.
    Returns a safe message if AI is unavailable.
    """

    if client is None:
        return (
            "AI analysis unavailable: API key not configured. "
            "Your report can still be reviewed by an administrator."
        )

    try:

        image_path = Path(image_path)

        if not image_path.exists():
            return "AI analysis unavailable: Image file not found."

        image_data = base64.b64encode(
            image_path.read_bytes()
        ).decode("utf-8")

        mime_type, _ = mimetypes.guess_type(
            str(image_path)
        )

        if mime_type is None:
            mime_type = "image/jpeg"

        image_url = (
            f"data:{mime_type};base64,{image_data}"
        )

        response = client.chat.completions.create(

            model=MODEL,

            messages=[

                {
                    "role": "system",

                    "content": """
                    You are CivicFix AI, an assistant helping
                    administrators understand community
                    infrastructure and environmental reports.

                    Analyse the supplied photograph and
                    resident's description carefully.

                    Do not invent observations.

                    Distinguish between what is visible
                    and what the resident reports.

                    Assess severity as:

                    Low
                    Medium
                    High

                    Provide:

                    1. Identified problem
                    2. Visual observations
                    3. Suggested severity
                    4. Recommended intervention

                    Your assessment is advisory.
                    Human administrators make final decisions.

                    If the photograph is unclear or the model
                    cannot interpret it, state this clearly.
                    """,

                },

                {
                    "role": "user",

                    "content": [

                        {
                            "type": "text",

                            "text": f"""
                            Report category: {category}

                            Resident description: {description}

                            Analyse the attached photograph
                            for CivicFix.
                            """
                        },

                        {
                            "type": "image_url",

                            "image_url": {
                                "url": image_url
                            }

                        }

                    ]

                }

            ],

            max_tokens=500

        )

        result = response.choices[0].message.content

        if not result:
            return "AI returned an empty assessment."

        return result

    except Exception as e:

        print(f"CivicFix AI analysis error: {e}")

        return (
            "AI analysis is temporarily unavailable. "
            "Your report has not been affected and can "
            "be reviewed manually by an administrator."
        )