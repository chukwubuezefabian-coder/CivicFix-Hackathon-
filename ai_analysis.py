import base64
import mimetypes

from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv


# Load API key from .env
load_dotenv()

# Connect to OpenAI
client = OpenAI()


def analyze_image(image_path, category, description):

    # Read the uploaded photograph
    image_path = Path(image_path)

    image_data = base64.b64encode(
        image_path.read_bytes()
    ).decode("utf-8")

    # Identify image format
    mime_type, _ = mimetypes.guess_type(str(image_path))

    if mime_type is None:
        mime_type = "image/jpeg"

    image_url = f"data:{mime_type};base64,{image_data}"

    # Send photograph and report details to AI
    response = client.responses.create(

        model="gpt-6.2-astra",

        instructions="""
        You are an AI assistant helping CivicFix analyse
        community infrastructure and environmental reports.

        Examine the photograph carefully.

        Identify the visible problem, describe the evidence,
        and suggest a severity level.

        Do not invent details that cannot be confirmed
        from the photograph.

        If the photograph is unclear, say so.

        Your analysis is advisory. Human administrators
        make the final decisions.
        """,

        input=[
            {
                "role": "user",

                "content": [

                    {
                        "type": "input_text",

                        "text": f"""
                        Reported category: {category}

                        Resident's description: {description}

                        Analyse this photograph for CivicFix.
                        Provide:

                        1. Identified problem
                        2. Visual observations
                        3. Suggested severity (Low, Medium or High)
                        4. Recommended action
                        """
                    },

                    {
                        "type": "input_image",
                        "image_url": image_url,
                        "detail": "auto"
                    }

                ]
            }
        ],

        max_output_tokens=350
    )

    return response.output_text