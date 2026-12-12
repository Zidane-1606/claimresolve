import streamlit as st
from datetime import date
from agent import read, read_denial, check_policy, verify_quotes, draft_appeal, review_deadline, next_action
from insurer import mock_insurer_reply

st.set_page_config(page_title="ClaimResolve", layout="centered")
st.title("ClaimResolve")
st.caption("Case A — Ravi Deshmukh")

if "result" not in st.session_state:
    with st.spinner("Reading denial and checking policy..."):
        letter = read("samples/case_a_denial_letter.txt")
        policy = read("samples/case_a_policy.txt")
        discharge = read("samples/case_a_discharge_summary.txt")
        bill = read("samples/case_a_hospital_bill.txt")

        denial = read_denial(letter)
        check = verify_quotes(check_policy(denial, policy, discharge, "12-10-2026"), policy)

        deadline = review_deadline(denial["letter_date"])
        days_left = (deadline - date.today()).days

        appeal_text = ""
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
            appeal_text = draft_appeal(letter, check, bill, discharge, policy, today, timing)

        st.session_state.result = {
            "denial": denial,
            "check": check,
            "deadline": deadline,
            "days_left": days_left,
            "appeal_text": appeal_text,
            "sent": False,
            "attempts": 0,
            "log": [],
        }

result = st.session_state.result

st.subheader("1. Denial analysis")
st.json(result["denial"])

if result["days_left"] >= 0:
    st.info(f"Review deadline: {result['deadline'].strftime('%d-%m-%Y')} ({result['days_left']} days left)")
else:
    st.warning(f"Review deadline {result['deadline'].strftime('%d-%m-%Y')} passed {-result['days_left']} days ago")

st.subheader("2. Agent decision")
decision = result["check"]["decision"]
st.write(f"**Decision:** {decision}")
st.write(result["check"]["reasoning"])

for p in result["check"]["supporting_points"]:
    badge = "✅ verified" if p["quote_verified"] else "⚠️ NOT verified — excluded"
    st.markdown(f"- **{p['clause']}** ({badge}): {p['point']}")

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
                reply = mock_insurer_reply(edited, result["attempts"], script)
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
                st.info("🔁 Agent will draft a stronger follow-up appeal and resend.")
                if st.button("Draft follow-up appeal"):
                    del st.session_state.result["reply"]
                    st.session_state.result["sent"] = False
                    st.rerun()
else:
    st.info("Agent determined no grounds to appeal. Case closed with explanation above.")