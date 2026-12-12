import os, json
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.5-flash-lite"


def mock_insurer_reply(appeal_text, attempt_number, case_script):
    """
    case_script: a short plain-English rule telling the mock insurer
    how to behave on this attempt, e.g. 'reject again, same reason'
    or 'ask for the discharge summary' or 'approve in full'.
    This keeps your demo repeatable — same script every run.
    """
    r = client.models.generate_content(
        model=MODEL,
        contents=f"""You are a claims desk at a health insurance company,
replying to a policyholder's appeal letter. This is appeal attempt
number {attempt_number}.

APPEAL LETTER RECEIVED:
{appeal_text}

YOUR INSTRUCTION FOR THIS REPLY (follow exactly, do not deviate):
{case_script}

Write a short, realistic insurer reply (plain text, 3-6 sentences,
formal tone). Then on a new line write only one of these exact tags:
STATUS: approved
STATUS: rejected
STATUS: more_info
""")
    text = r.text
    status = "rejected"
    for line in text.splitlines():
        if line.strip().upper().startswith("STATUS:"):
            status = line.split(":", 1)[1].strip().lower()
    message = text.split("STATUS:")[0].strip()
    return {"status": status, "message": message}


if __name__ == "__main__":
    with open("appeal_case_a.txt", encoding="utf-8") as f:
        appeal = f.read()

    # Fixed script for your demo: reject once, then approve.
    # Change this list to rehearse other outcomes.
    script = [
        "Reject the appeal again. Repeat that the waiting period is not met. Do not explain further.",
        "Approve the claim in full. Acknowledge the waiting period was indeed completed.",
    ]

    reply = mock_insurer_reply(appeal, 1, script[0])
    print(json.dumps(reply, indent=2))