import json
from agent import client, MODEL


def draft_followup(previous_appeal, insurer_reply, check, policy, discharge, bill, today):
    good_points = [p for p in check["supporting_points"] if p["quote_verified"]]
    r = client.models.generate_content(
        model=MODEL,
        contents=f"""Write a stronger follow-up appeal letter for the patient, after the insurer rejected the first appeal.

OUR PREVIOUS APPEAL:
{previous_appeal}

INSURER'S LATEST REPLY:
{insurer_reply}

VERIFIED POLICY POINTS (use only these for policy arguments):
{json.dumps(good_points, indent=2)}

DISCHARGE SUMMARY:
{discharge}

ITEMISED BILL:
{bill}

POLICY TEXT (use only to cite clause numbers and the grievance route):
{policy}

Letter date: {today}. Use exactly this date.

What the letter must do:
- Answer each objection in the insurer's reply directly, one by one.
- If the insurer relies on an opinion (for example a medical panel) without giving
  details, ask them to provide in writing the specific finding and the exact policy
  clause that supports it.
- Repeat the strongest verified policy point with its clause number and quote.
- Do not admit or apologise for any delay. If the insurer raised the review window,
  politely ask them to decide on the merits.
- State that if the claim is not resolved, the patient will take it to the insurer's
  Grievance Officer and then the Insurance Ombudsman, as the policy's grievance
  section allows (cite that clause number from the POLICY TEXT).
- Ask for a written reply within 15 days.

Rules: use only facts given above. Never invent dates, amounts, clauses or medical
facts. Write in the first person as the patient (I, my). Never use "we".
Do not state an exact number of months of coverage. Say "well over 36 months" and
give the policy start date and the admission date instead.
If a detail is missing, write [MISSING]. Plain text, no markdown.""")
    return r.text