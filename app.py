import streamlit as st
from datetime import date, datetime
from agent import read, read_denial, check_policy, verify_quotes, draft_appeal, review_deadline, next_action
from insurer import mock_insurer_reply
from followup import draft_followup
from docreader import extract_text

CASES = {
    "Case A - Wrong denial (Ravi Deshmukh)": {"prefix": "case_a", "admission": "12-10-2026"},
    "Case C - Valid denial (Meera Joshi)": {"prefix": "case_c", "admission": "20-11-2026"},
}
UPLOAD = "Upload your own documents (PDF or TXT)"


def analyse(letter, policy, discharge, bill, admission):
    with st.spinner("Reading denial and checking policy..."):
        denial = read_denial(letter)
        check = verify_quotes(check_policy(denial, policy, discharge, admission), policy)

        try:
            deadline = review_deadline(denial["letter_date"])
            days_left = (deadline - date.today()).days
        except Exception:
            deadline, days_left = None, None

        appeal_text = ""
        if check.get("decision") == "appeal":
            today = date.today().strftime("%d-%m-%Y")
            if deadline is None:
                timing = ("The rejection letter date could not be read. Do not mention "
                          "any time limit or review window.")
            elif days_left >= 0:
                dl = deadline.strftime("%d-%m-%Y")
                timing = (f"The rejection letter is dated {denial['letter_date']}. "
                          f"This letter is within the 30-day review window, which ends on {dl}. "
                          "You may say so.")
            else:
                dl = deadline.strftime("%d-%m-%Y")
                timing = (f"The rejection letter is dated {denial['letter_date']}. "
                          f"The 30-day review window ended on {dl}. Do NOT say this letter "
                          "is within the time limit, and do NOT apologise for or admit any delay. "
                          "Do not mention the 30-day window. Ask the insurer to review the claim "
                          "on its merits because the denial is wrong under the policy's own terms.")
            appeal_text = draft_appeal(letter, check, bill, discharge, policy, today, timing)

        return {
            "denial": denial,
            "check": check,
            "deadline": deadline,
            "days_left": days_left,
            "appeal_text": appeal_text,
            "policy": policy,
            "discharge": discharge,
            "bill": bill,
            "sent": False,
            "attempts": 0,
            "log": [],
        }


st.set_page_config(page_title="ClaimResolve", layout="centered")
st.title("ClaimResolve")

choice = st.selectbox("Choose a case", list(CASES) + [UPLOAD])
if st.session_state.get("case") != choice:
    st.session_state.pop("result", None)
    st.session_state["case"] = choice

if choice == UPLOAD:
    st.warning("Privacy: the text of uploaded files is sent to the Gemini API. "
               "Use only fictional or sample documents, not real medical records.")
    with st.expander("Upload documents", expanded="result" not in st.session_state):
        up_letter = st.file_uploader("Denial letter (required)", type=["pdf", "txt"], key="up_letter")
        up_policy = st.file_uploader("Policy document (required)", type=["pdf", "txt"], key="up_policy")
        up_discharge = st.file_uploader("Discharge summary (optional)", type=["pdf", "txt"], key="up_discharge")
        up_bill = st.file_uploader("Hospital bill (optional)", type=["pdf", "txt"], key="up_bill")
        admission = st.text_input("Admission date (DD-MM-YYYY)", key="up_admission")
        go = st.button("Analyse claim")

    if go:
        problems = []
        if not up_letter:
            problems.append("Please upload the denial letter.")
        if not up_policy:
            problems.append("Please upload the policy document.")
        try:
            datetime.strptime(admission.strip(), "%d-%m-%Y")
        except ValueError:
            problems.append("Please enter the admission date as DD-MM-YYYY.")
        if problems:
            st.error(" ".join(problems))
            st.stop()

        letter = extract_text(up_letter)
        policy = extract_text(up_policy)
        discharge = extract_text(up_discharge) if up_discharge else "Not provided."
        bill = extract_text(up_bill) if up_bill else "Not provided."
        if not letter or not policy:
            st.error("Could not read text from the denial letter or policy. Scanned PDFs are "
                     "not supported yet. Use a text-based PDF or a TXT file.")
            st.stop()
        st.session_state.result = analyse(letter, policy, discharge or "Not provided.",
                                          bill or "Not provided.", admission.strip())
    elif "result" not in st.session_state:
        st.stop()
else:
    if "result" not in st.session_state:
        case = CASES[choice]
        p = case["prefix"]
        st.session_state.result = analyse(
            read(f"samples/{p}_denial_letter.txt"),
            read(f"samples/{p}_policy.txt"),
            read(f"samples/{p}_discharge_summary.txt"),
            read(f"samples/{p}_hospital_bill.txt"),
            case["admission"])

result = st.session_state.result
st.caption(choice)

st.subheader("1. Denial analysis")
st.json(result["denial"])

if result["deadline"] is None:
    st.info("The rejection letter date could not be read, so the review deadline is unknown.")
elif result["days_left"] >= 0:
    st.info(f"Review deadline: {result['deadline'].strftime('%d-%m-%Y')} ({result['days_left']} days left)")
else:
    st.warning(f"Review deadline {result['deadline'].strftime('%d-%m-%Y')} passed {-result['days_left']} days ago")

st.subheader("2. Agent decision")
decision = result["check"].get("decision")
st.write(f"**Decision:** {decision}")
st.write(result["check"].get("reasoning", ""))

for pt in result["check"].get("supporting_points", []):
    badge = "✅ verified" if pt.get("quote_verified") else "⚠️ NOT verified — excluded"
    st.markdown(f"- **{pt.get('clause', '')}** ({badge}): {pt.get('point', '')}")

if decision == "appeal":
    st.subheader("3. Draft appeal — review before sending")
    edited = st.text_area("Appeal letter", value=result["appeal_text"], height=400)

    if not result["sent"]:
        if st.button("✅ Approve and send to insurer"):
            st.session_state.result["appeal_text"] = edited
            st.session_state.result["sent"] = True
            st.session_state.result["attempts"] += 1
            st.session_state.result["log"].append(f"Appeal #{result['attempts']} sent to insurer.")
            st.rerun()
    else:
        st.success("Appeal sent to insurer.")

        st.subheader("4. Case timeline")
        for entry in result["log"]:
            st.write(f"- {entry}")

        if "reply" not in result:
            if st.button("📨 Check for insurer reply"):
                script = ("Reject the appeal again, repeat the waiting period reason."
                          if result["attempts"] == 1
                          else "Approve the claim in full.")
                reply = mock_insurer_reply(result["appeal_text"], result["attempts"], script)
                st.session_state.result["reply"] = reply
                st.session_state.result["log"].append(f"Insurer replied: {reply['status'].upper()}")
                st.rerun()
        else:
            reply = result["reply"]
            st.write(f"**Insurer status:** {reply['status']}")
            st.write(reply["message"])

            action = next_action(reply["status"], result["attempts"])

            action_logged_key = f"action_logged_{result['attempts']}"
            if action_logged_key not in result:
                st.session_state.result["log"].append(f"Agent decision: {action}")
                st.session_state.result[action_logged_key] = True

            if action == "close_resolved":
                st.success("✅ Case resolved — claim approved.")
            elif action == "escalate_to_gro":
                st.warning("⚠️ Escalating to Insurer's Grievance Officer (next: Bima Bharosa → Ombudsman).")
            elif action == "attach_documents_and_resend":
                st.info("📎 Agent needs more documents from patient before resending.")
            elif action == "draft_stronger_appeal":
                st.info("🔁 Agent will draft a stronger follow-up appeal that answers the insurer's objections.")
                if st.button("Draft follow-up appeal"):
                    with st.spinner("Drafting follow-up appeal..."):
                        new_text = draft_followup(
                            result["appeal_text"], reply["message"], result["check"],
                            result["policy"], result["discharge"], result["bill"],
                            date.today().strftime("%d-%m-%Y"))
                    st.session_state.result["appeal_text"] = new_text
                    del st.session_state.result["reply"]
                    st.session_state.result["sent"] = False
                    st.session_state.result["log"].append("Agent drafted a follow-up appeal for approval.")
                    st.rerun()
elif decision == "need_documents":
    st.subheader("3. Documents needed")
    st.warning("The agent needs more documents from the patient before it can appeal. See the reasoning above.")
else:
    st.subheader("3. No appeal")
    st.info("The agent found the denial is valid under the policy, so it will not appeal. Case closed with the explanation above.")