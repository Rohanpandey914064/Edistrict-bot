import json
import mimetypes
import os
from google import genai
from google.genai import types
from schema import IncomeData

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

PROMPT = """Ye Indian documents hain (Aadhaar, address proof, income proof etc.).
Inse income certificate ke liye data nikalo aur SIRF ek JSON object do, aur kuch nahi.
Keys: applicant_name, father_name, mother_name, dob (DD/MM/YYYY), gender (Male/Female/Other),
aadhaar_number (12 digit, bina space), mobile, email, address, village_city, tehsil, district,
state, pincode, occupation, annual_income (sirf number), income_source, purpose.
Rules: naam English capital letters me likho. Jo cheez document me na dikhe use "" rakho, andaza mat lagao."""


def extract(files: list[tuple[str, bytes]]) -> dict:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY set nahi hai. Environment variable ya .env me GEMINI_API_KEY dalo.")

    client = genai.Client(api_key=api_key)

    contents: list = []
    for name, data in files:
        mt = mimetypes.guess_type(name)[0] or "image/jpeg"
        contents.append(types.Part.from_bytes(data=data, mime_type=mt))
    contents.append(PROMPT)

    response = client.models.generate_content(
        model=MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=IncomeData,
            temperature=0.1,
        ),
    )
    text = (response.text or "").replace("```json", "").replace("```", "").strip()
    return json.loads(text)
