import streamlit as st
import pandas as pd
import os
from openai import OpenAI
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

# ----------------- CONFIG -----------------
st.set_page_config(page_title="LinkedIn Lead Outreach AI", layout="wide")

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

st.title("🚀 LinkedIn Lead Outreach AI")

# ----------------- CSV UPLOAD -----------------
uploaded_file = st.file_uploader("Upload your leads CSV", type="csv")

if uploaded_file:
    leads = pd.read_csv(uploaded_file)
    st.success("✅ CSV loaded successfully")

    required_cols = ["name", "title", "company", "industry", "country", "email", "mobile"]
    missing = [c for c in required_cols if c not in leads.columns]

    if missing:
        st.error(f"❌ Missing columns: {missing}")
        st.stop()

    # ----------------- FILTERS -----------------
    industry = st.selectbox("Industry", ["All"] + sorted(leads["industry"].dropna().unique()))
    country = st.selectbox("Country", ["All"] + sorted(leads["country"].dropna().unique()))
    title = st.selectbox("Job Title", ["All"] + sorted(leads["title"].dropna().unique()))

    filtered = leads.copy()

    if industry != "All":
        filtered = filtered[filtered["industry"] == industry]
    if country != "All":
        filtered = filtered[filtered["country"] == country]
    if title != "All":
        filtered = filtered[filtered["title"] == title]

    st.info(f"🎯 Filtered Leads: {len(filtered)}")

    # ----------------- GENERATE MESSAGES -----------------
    if st.button("Generate Outreach Messages"):
        messages = []

        with st.spinner("Generating messages..."):
            for _, lead in filtered.iterrows():
                prompt = f"""
Write a short, friendly LinkedIn outreach message.

Name: {lead['name']}
Title: {lead['title']}
Company: {lead['company']}
Industry: {lead['industry']}
Country: {lead['country']}
"""

                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You are a professional LinkedIn outreach assistant."},
                        {"role": "user", "content": prompt}
                    ]
                )

                messages.append(response.choices[0].message.content)

        filtered["outreach_message"] = messages

        # ✅ Persist data across reruns
        st.session_state["filtered"] = filtered

        st.success("✅ Messages generated")
        st.dataframe(filtered[["name", "email", "outreach_message"]])

    # ----------------- EMAIL SENDING -----------------
    st.divider()
    st.subheader("📧 Send Emails (Optional)")

    send_email = st.checkbox("Enable Email Sending")

    if send_email:
        EMAIL = st.text_input("eventix18@gmail.com")
        APP_PASSWORD = st.text_input("ufvuqrkmeyaqgunm", type="password")

        if st.button("Send Emails"):
            # ✅ Safety check
            if "filtered" not in st.session_state or "outreach_message" not in st.session_state["filtered"].columns:
                st.error("❌ Please generate outreach messages first.")
                st.stop()

            filtered = st.session_state["filtered"]

            try:
                server = smtplib.SMTP("smtp.gmail.com", 587)
                server.starttls()
                server.login(EMAIL, APP_PASSWORD)

                with st.spinner("Sending emails..."):
                    for _, lead in filtered.iterrows():
                        msg = MIMEMultipart()
                        msg["From"] = EMAIL
                        msg["To"] = lead["email"]
                        msg["Subject"] = f"Hi {lead['name']}"

                        msg.attach(MIMEText(lead["outreach_message"], "plain"))
                        server.send_message(msg)

                server.quit()
                st.success("✅ Emails sent successfully")

            except Exception as e:
                st.error(f"❌ Email error: {e}")
