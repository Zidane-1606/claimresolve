import os, json
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.5-flash-lite"

with open("samples/case_a_denial_letter.txt", encoding="utf-8") as f:
    letter = f.read()

prompt = f"""Extract details from this insurance denial letter.
Return only JSON with keys: claim_number, amount_claimed, amount_payable,
reason_given, clause_cited, letter_date.
If something is missing, use null. Do not guess.

LETTER:
{letter}"""

r = client.models.generate_content(
    model=MODEL,
    contents=prompt,
    config={"response_mime_type": "application/json"})
print(json.dumps(json.loads(r.text), indent=2))