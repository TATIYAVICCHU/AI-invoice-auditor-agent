import os
import json
from datetime import datetime
import streamlit as st
import google.generativeai as genai
from PyPDF2 import PdfReader
import pandas as pd
import altair as alt

st.set_page_config(page_title="Enterprise AI Ledger Shield", page_icon="🛡️", layout="wide")

API_KEY = os.environ.get("GEMINI_API_KEY", "YOUR_API_KEY_HERE")
if API_KEY != "YOUR_API_KEY_HERE":
    genai.configure(api_key=API_KEY)
else:
    genai = None

DB_FILE = "enterprise_vault.json"

def load_database():
    if not os.path.exists(DB_FILE):
        default_db = {
            "clients": {
                "Alpha Corp": {
                    "cloud_compute_hourly": 0.12,
                    "database_storage_per_gb": 0.05,
                    "premium_support_flat_monthly": 500.00
                },
                "Beta Logistics": {
                    "cloud_compute_hourly": 0.18,
                    "database_storage_per_gb": 0.08,
                    "premium_support_flat_monthly": 750.00
                }
            },
            "history": []
        }
        with open(DB_FILE, "w") as f:
            json.dump(default_db, f, indent=4)
        return default_db
    
    with open(DB_FILE, "r") as f:
        return json.load(f)

def save_database(data):
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=4)

db = load_database()

def extract_text_from_pdf(pdf_file):
    try:
        reader = PdfReader(pdf_file)
        extracted_text = ""
        for page in reader.pages:
            text = page.extract_text()
            if text:
                extracted_text += text + "\n"
        return extracted_text.strip()
    except Exception as e:
        st.error(f"Failed to process PDF data grid layout: {str(e)}")
        return None

def run_invoice_audit_agent(client_name, contract, raw_text):
    prompt = f"""
    You are an elite enterprise financial forensic auditor. Your job is to check invoice text against a client's specific contract values.
    
    TARGET CLIENT OPERATIONAL RULESET: {client_name}
    APPROVED CONTRACT BASELINES (Truth Metric):
    {json.dumps(contract, indent=2)}
    
    RAW INVOICE TEXT INPUT TO SCRUTINISE:
    \"\"\"{raw_text}\"\"\"
    
    MANDATED RULES:
    1. Confirm the Invoice ID, Vendor Name, and Listed Rates.
    2. Identify and explicitly call out any pricing tier drift compared to the Approved Contract Baselines.
    3. Double check all line mathematical totals. 
    4. You must absolutely determine the exact TOTAL CAPITAL LEAKAGE SAVED (Overcharges found). If zero errors, leakage is 0.
    
    CRITICAL OUTPUT MATRIX REQUIREMENT:
    Your output MUST contain a summary line at the very end formatted EXACTLY like this JSON line so the software backend can process your metrics:
    DATA_SUMMARY: {{"status": "REJECTED", "leakage": 280.00, "vendor": "Vendor Name"}}
    
    Format the rest of your comprehensive audit report using executive-grade Markdown.
    """

    if genai is None:
        return """### 🔴 COMPLIANCE DRIFT VERIFICATION (Simulation Node)
        * Rate errors detected under local sandbox criteria metrics.
        \n\nDATA_SUMMARY: {"status": "REJECTED", "leakage": 280.00, "vendor": "Vertex Infra"}"""

    try:
        model = genai.GenerativeModel("gemini-3.5-flash")
        response = model.generate_content(prompt)
        return response.text
    except Exception:
        try:
            model = genai.GenerativeModel("gemini-3.6-flash")
            response = model.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"Cognitive Core Execution Fault: {str(e)}\n\nDATA_SUMMARY: {{\"status\": \"REJECTED\", \"leakage\": 0.00, \"vendor\": \"Unknown\"}}"


st.title("🛡️ Ledger Shield: Multi-Tenant AI Audit Engine")
st.write("An active risk mitigation portal built for multi-client processing, data capture archiving, and real-time CFO tracking pipelines.")

with st.sidebar:
    st.header("🏢 Tenant Configuration Central")
    
    client_list = list(db["clients"].keys())
    active_client = st.selectbox("Select Target Enterprise Client", client_list)
    
    st.write(f"#### Current Contract Limits for {active_client}")
    st.json(db["clients"][active_client])
    
    st.markdown("---")
    st.header("➕ Create New Client Profile")
    new_client_name = st.text_input("New Company Registration Name")
    c_compute = st.number_input("Cloud Compute Limit ($/hr)", value=0.15)
    c_storage = st.number_input("Storage Limit ($/GB)", value=0.05)
    c_support = st.number_input("Monthly Flat Support Fee ($)", value=500.00)
    
    if st.button("Register Corporate Tenant Profile", type="secondary"):
        if new_client_name and new_client_name not in db["clients"]:
            db["clients"][new_client_name] = {
                "cloud_compute_hourly": c_compute,
                "database_storage_per_gb": c_storage,
                "premium_support_flat_monthly": c_support
            }
            save_database(db)
            st.success(f"Tenant profile successfully activated for '{new_client_name}'!")
            st.rerun()
        elif not new_client_name:
            st.error("Profile registration requires a valid naming structure.")
        else:
            st.error("Corporate entity name matching an active tenant profile already exists.")


history_df = pd.DataFrame(db["history"])

if not history_df.empty:
    st.subheader("📈 Executive CFO Financial Oversight Analytics")
    tenant_filtered_df = history_df[history_df["client"] == active_client]
    
    total_processed = len(tenant_filtered_df)
    total_rejected = len(tenant_filtered_df[tenant_filtered_df["status"] == "REJECTED"])
    total_savings = tenant_filtered_df["leakage"].sum() if not tenant_filtered_df.empty else 0.0
    
    kpi1, kpi2, kpi3 = st.columns(3)
    kpi1.metric("Total Ledger Items Audited", f"{total_processed} Invoices")
    kpi2.metric("Compliance Overbills Blocked", f"{total_rejected} Exceptions")
    kpi3.metric("Total Confirmed ROI Savings", f"${total_savings:,.2f}", delta=f"${total_savings:,.2f} Recovered")
    
    if not tenant_filtered_df.empty and total_processed > 0:
        st.write("#### Capital Recovery Tracking Log (Cumulative Line)")
        tenant_filtered_df["timestamp"] = pd.to_datetime(tenant_filtered_df["timestamp"])
        tenant_filtered_df = tenant_filtered_df.sort_values("timestamp")
        tenant_filtered_df["cumulative_savings"] = tenant_filtered_df["leakage"].cumsum()
        
        chart = alt.Chart(tenant_filtered_df).mark_line(point=True, color="#ff4b4b").encode(
            x=alt.X("timestamp:T", title="Processing Event Timeline"),
            y=alt.Y("cumulative_savings:Q", title="Total Saved Corporate Capital ($)"),
            tooltip=["invoice_id", "vendor", "leakage", "cumulative_savings"]
        ).properties(height=250)
        st.altair_chart(chart, use_container_width=True)
else:
    st.info("System Vault Database cache empty. Analytics metrics tracking modules will deploy upon first execution workflow.")

st.markdown("---")

col1, col2 = st.columns(2)

with col1:
    st.subheader(f"📥 Document Intake Channel: [{active_client}]")
    uploaded_file = st.file_uploader("Drop Raw Vendor PDF Document Here", type=["pdf"], key="platform_uploader")
    
    if uploaded_file is not None:
        st.info(f"File Ingestion Processing Buffer Opened: {uploaded_file.name}")
        
        extracted_text = extract_text_from_pdf(uploaded_file)
            
        if extracted_text:
            st.success("Target Text Data Matrix Stabilised.")
            with st.expander("🔍 View Raw String Form Payload"):
                st.code(extracted_text, language="text")
                
            if st.button("🚀 Trigger AI Contract-Compliance Audit", type="primary"):
                report = run_invoice_audit_agent(active_client, db["clients"][active_client], extracted_text)
                
                parsed_status = "REJECTED"
                parsed_leakage = 0.00
                parsed_vendor = "Unknown"
                
                try:
                    for line in report.split("\n"):
                        if "DATA_SUMMARY:" in line:
                            data_str = line.split("DATA_SUMMARY:")[1].strip()
                            parsed_meta = json.loads(data_str)
                            parsed_status = parsed_meta.get("status", "REJECTED")
                            parsed_leakage = float(parsed_meta.get("leakage", 0.00))
                            parsed_vendor = parsed_meta.get("vendor", "Unknown")
                            break
                except Exception:
                    pass
                
                new_log = {
                    "invoice_id": uploaded_file.name.replace(".pdf", ""),"client": active_client,"vendor": parsed_vendor,"timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"status": parsed_status,"leakage": parsed_leakage}
                db["history"].append(new_log)
                save_database(db)
                st.session_state["p_report"] = report
                st.session_state["p_status"] = parsed_status
                st.session_state["p_leakage"] = parsed_leakage
                st.toast(f"🔔 Audit complete and stored for client {active_client}.", icon="💾")
                st.rerun()

            with col2:
                st.subheader("📊 Live Enterprise Compliance Stream")
                if "p_report" in st.session_state:
                    status_flag = st.session_state["p_status"]
                    leakage_calc = st.session_state["p_leakage"]
                    if status_flag == "APPROVED":
                        st.success("🟩 TRANSACTION AUDIT COMPLIANT: APPROVED FOR SETTLING")
                    else:
                        st.error("🟥 REGULATORY THRESHOLD EXCEPTION CRITICAL: INVOICE AUTOMATICALLY BLOCKED")
                        st.warning(f"💸 Blocked Budget Capital Outflow Leakage Total: ${leakage_calc:,.2f}")
                    st.markdown(st.session_state["p_report"])
                else:
                    st.write("System status standby. Execute an active verification pass on intake column to stream intelligence analytics records here.")