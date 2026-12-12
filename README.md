# ClaimResolve

An AI agent that helps a patient fight a wrongly denied medical insurance claim.
It reads the denial, checks it against the policy, writes an appeal, and follows
up with the insurer until the claim is resolved.

This is a prototype built with sample data. The insurer is simulated by a second
AI agent, and all names, policies and documents are fictional.

## How it works

1. Read the denial letter and pull out the reason and the clause cited.
2. Check the denial against the policy text and work out the dates.
3. Decide: appeal, need more documents, or valid denial.
4. Draft an appeal that quotes the policy. Every quote is checked against the
   policy text in code, so the agent cannot invent a clause.
5. The patient reviews and approves the letter before anything is sent.
6. A simulated insurer replies (approve, reject, or ask for more).
7. The agent reads the reply and decides what to do next, such as drafting a
   stronger appeal, until the claim is resolved.

## Sample cases

- **Case A (wrong denial):** a Rs. 80,000 claim is rejected as a "pre-existing
  disease", but the policy's 36-month waiting period ended years before the
  admission. The agent finds this and appeals. When the simulated insurer
  rejects the first appeal, the agent writes a stronger follow-up that answers
  the insurer's objection, and the claim is approved on the second appeal.
- **Case C (valid denial):** a cosmetic surgery claim is rejected under the
  policy's cosmetic exclusion. The agent agrees the denial is valid, explains
  the clause, and closes the case without appealing.

Pick a case from the dropdown at the top of the app, or choose
"Upload your own documents" to try text-based PDF or TXT files of your own
(denial letter and policy are required; discharge summary and bill are optional).

### Case A: the agent decides to appeal

![Case A decision](screenshots/case_a_decision.png)

### Case A: follow-up and approval

![Case A resolved](screenshots/case_a_resolved.png)

### Case C: the agent advises not to appeal

![Case C](screenshots/case_c.png)

## Tech

Python, Streamlit, Google Gemini API, python-dotenv.

## Run it

```text
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the project folder:

```text
GEMINI_API_KEY=your_key_here
```

Then run:

```text
streamlit run app.py
```

## Files

- `app.py`: Streamlit screens, case selector and the follow-up loop
- `agent.py`: reading, policy check, quote verification, appeal drafting
- `followup.py`: writes the stronger follow-up appeal
- `docreader.py`: reads text from uploaded PDF and TXT files
- `insurer.py`: the simulated insurer
- `samples/`: fictional policy, denial letter, discharge summary and bill

## Limits and next steps

- The insurer is simulated with a fixed rule per attempt so the demo is repeatable.
- Uploaded documents must be text-based. Scanned PDFs need OCR, which is not added yet.
- Only tested on fictional documents. Long, messy real policies may be misread, so the
  patient must check every letter. Do not upload real medical records: file text is
  sent to the Gemini API.
- Planned: a missing-document case (Case B).
- Planned: a "simulate days later" reminder when the insurer is silent.
- It is a prototype, not legal or financial advice.
