import os, json
from datetime import date, datetime, timedelta
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.5-flash-lite"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def ask_json(prompt):
    r = client.models.generate_content(
        model=MODEL, contents=prompt,
        config={"response_mime_type": "application/json"})
    return json.loads(r.text)


def read_denial(letter):
    return ask_json(f"""Extract details from this insurance denial letter.
Return only JSON with keys: claim_number, amount_claimed, amount_payable,
reason_given, clause_cited, letter_date.
If something is missing, use null. Do not guess.

LETTER:
{letter}""")


def check_policy(denial, policy, discharge, claim_date):
    return ask_json(f"""You are a patient's insurance advocate.
Decide whether this claim denial can be challenged, using ONLY the policy text.

DENIAL DETAILS:
{json.dumps(denial)}

HOSPITAL DISCHARGE SUMMARY:
{discharge}

POLICY TEXT:
{policy}

Check the dates carefully: work out when any waiting period ended and
compare it with the admission date ({claim_date}).

Return only JSON with these keys:
- decision: one of appeal, need_documents, valid_denial
- reasoning: 2-3 plain sentences
- supporting_points: a list of objects with keys point, clause, quote

Rules: each quote must be copied word for word from the POLICY TEXT.
Never invent a clause or a fact. If unsure, say so in reasoning.""")


def norm(text):
    return " ".join(text.split()).lower()


def verify_quotes(result, policy):
    p = norm(policy)
    for item in result.get("supporting_points", []):
        item["quote_verified"] = norm(item.get("quote", "")) in p
    return result


def review_deadline(letter_date, days=30):
    d = datetime.strptime(letter_date, "%d-%m-%Y").date()
    return d + timedelta(days=days)


def next_action(status, attempts, max_attempts=2):
    """
    Decides what the agent does after reading the insurer's reply.
    This is the 'agentic' part: no human tells it what to do next.
    """
    if status == "approved":
        return "close_resolved"
    if status == "more_info":
        return "attach_documents_and_resend"
    if status == "rejected" and attempts < max_attempts:
        return "draft_stronger_appeal"
    if status == "rejected" and attempts >= max_attempts:
        return "escalate_to_gro"
    return "escalate_to_gro"


def draft_appeal(letter, check, bill, discharge, policy, today, timing):
    good_points = [p for p in check["supporting_points"] if p["quote_verified"]]
    r = client.models.generate_content(
        model=MODEL,
        contents=f"""Write a formal insurance claim appeal letter for the patient.

DENIAL LETTER:
{letter}

VERIFIED POLICY POINTS (use only these for policy arguments):
{json.dumps(good_points, indent=2)}

DISCHARGE SUMMARY:
{discharge}

ITEMISED BILL:
{bill}

POLICY TEXT (use only to cite clause numbers):
{policy}

Letter date: {today}. Use exactly this date.

TIMING (follow this exactly): {timing}

Structure: subject line with claim and policy number, short summary of the
claim, why the denial is wrong (each point tied to its clause number and quote),
list of documents attached, the action requested (reconsider and pay in full),
and a request for a written reply within 15 days.
State that this letter is the written review request under the policy's
claim procedure clause (cite its clause number from the POLICY TEXT).
In the attached documents list include: the rejection letter, the discharge
summary, the itemised bill, and the policy schedule page showing the first
inception date.

Rules: use only facts given above. Never invent dates, amounts or clauses.
If a detail is missing, write [MISSING]. Plain text, no markdown.""")
    return r.text


if __name__ == "__main__":
    letter = read("samples/case_a_denial_letter.txt")
    policy = read("samples/case_a_policy.txt")
    discharge = read("samples/case_a_discharge_summary.txt")
    bill = read("samples/case_a_hospital_bill.txt")

    denial = read_denial(letter)
    check = verify_quotes(check_policy(denial, policy, discharge, "12-10-2026"), policy)
    print("DECISION:", check["decision"])

    deadline = review_deadline(denial["letter_date"])
    days_left = (deadline - date.today()).days
    if days_left >= 0:
        print(f"Review deadline: {deadline.strftime('%d-%m-%Y')} ({days_left} days left)")
    else:
        print(f"WARNING: review deadline {deadline.strftime('%d-%m-%Y')} passed {-days_left} days ago")

    if check["decision"] == "appeal":
        today = date.today().strftime("%d-%m-%Y")
        dl = deadline.strftime("%d-%m-%Y")
        if days_left >= 0:
            timing = (f"The rejection letter is dated {denial['letter_date']}. "
                      f"This letter is within the 30-day review window, which ends on {dl}. "
                      "You may say so.")
        else:
            timing = (f"The rejection letter is dated {denial['letter_date']}. "
                      f"The 30-day review window ended on {dl}. Do NOT say this letter "
                      "is within the time limit. Politely ask the insurer to consider "
                      "the review despite the delay, because the denial is wrong on "
                      "the policy's own terms.")
        appeal = draft_appeal(letter, check, bill, discharge, policy, today, timing)
        with open("appeal_case_a.txt", "w", encoding="utf-8") as f:
            f.write(appeal)
        print("\n" + appeal)