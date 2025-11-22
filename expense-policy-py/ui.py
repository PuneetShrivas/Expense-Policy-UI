# app.py
import streamlit as st
import requests
import json
from datetime import datetime, date

# ---- Configuration ----
API_URL = "https://cloud.flowiseai.com/api/v1/prediction/d0369a5c-4cbf-4145-9e64-f71f16c2899f"
# Use the header provided in your example. In production, load from secrets instead.
HEADERS = {
    "Authorization": "Bearer X2PPXL8ygD-YHg64A_UT9VwVMjyaIRONUDtOUl3qCaQ",
    "Content-Type": "application/json",
}

# Predefined categories
CATEGORIES = [
    "Travel",
    "Meals",
    "Software",
    "Hardware",
    "Office Supplies",
    "Training",
    "Other",
]

st.set_page_config(page_title="Expense Assistant", page_icon="💳", layout="centered")

# ---- Styling ----
st.markdown(
    """
    <style>
    /* Global Font & Colors */
    body {
        font-family: 'Inter', sans-serif;
        background-color: #f8f9fa;
    }
    
    /* Main Container */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 700px;
    }

    /* Card Styling for Form */
    [data-testid="stForm"] {
        background-color: white;
        padding: 24px;
        border-radius: 16px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.05);
        border: 1px solid #e9ecef;
    }

    /* Result Box */
    .result-box {
        padding: 24px;
        border-radius: 16px;
        margin-top: 20px;
        animation: fadeIn 0.5s ease-in-out;
    }
    .result-approved {
        background-color: #d1e7dd;
        color: #0f5132;
        border: 1px solid #badbcc;
    }
    .result-flagged {
        background-color: #f8d7da;
        color: #842029;
        border: 1px solid #f5c2c7;
    }
    .result-neutral {
        background-color: #e2e3e5;
        color: #41464b;
        border: 1px solid #d3d6d8;
    }

    /* Typography */
    h1 {
        font-weight: 700 !important;
        color: #212529;
        margin-bottom: 0.5rem !important;
    }
    h3 {
        font-weight: 600 !important;
        color: #343a40;
    }
    .caption {
        font-size: 1rem;
        color: #6c757d;
        margin-bottom: 2rem;
    }
    
    /* Form Elements */
    .stButton button {
        width: 100%;
        border-radius: 8px;
        font-weight: 600;
        padding-top: 0.5rem;
        padding-bottom: 0.5rem;
    }
    
    /* Animations */
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---- Header ----
st.title("Expense Policy Assistant")
st.markdown("<p class='caption'>Submit your expense details below to instantly check if it aligns with our company policy.</p>", unsafe_allow_html=True)

# ---- Form ----
with st.container():
    # Removed the st.markdown wrapper that was causing the extra box
    with st.form("expense_form", clear_on_submit=False):
        st.subheader("New Expense")
        
        description = st.text_area(
            "Description",
            value="Zoom annual license",
            help="Briefly describe what this expense is for.",
            max_chars=500,
            placeholder="e.g. Team lunch at Italian restaurant"
        )
        
        col1, col2 = st.columns(2)
        with col1:
            amount = st.number_input(
                "Amount (USD)",
                min_value=0.0,
                value=300.0,
                step=1.0,
                format="%.2f"
            )
        with col2:
            category = st.selectbox("Category", options=CATEGORIES, index=CATEGORIES.index("Software") if "Software" in CATEGORIES else 0)
            
        expense_date = st.date_input("Date of Expense", value=date.today())

        st.markdown("<br>", unsafe_allow_html=True)
        submitted = st.form_submit_button("Check Policy Compliance", type="primary")

# ---- Validation & API call ----
def build_payload(description: str, amount: float, category: str, expense_date: date) -> dict:
    date_str = expense_date.strftime("%b-%d-%Y")
    question_obj = {
        "description": description,
        "amount": f"{amount:.2f}",
        "category": category,
        "expense_date": date_str,
    }
    payload = {"question": json.dumps(question_obj)}
    return payload

def call_api(payload: dict, timeout: int = 15):
    try:
        resp = requests.post(API_URL, headers=HEADERS, json=payload, timeout=timeout)
    except requests.Timeout:
        return {"error": "timeout", "message": "The request timed out. Please try again."}
    except requests.RequestException as e:
        return {"error": "network", "message": "Network error. Please check your connection.", "details": str(e)}

    if not resp.ok:
        return {"error": "server", "message": "Something went wrong on the server side.", "status_code": resp.status_code, "text": resp.text}

    try:
        data = resp.json()
    except ValueError:
        return {"error": "format", "message": "Received invalid response format.", "text": resp.text}

    return {"ok": True, "data": data}

# ---- Logic ----
if submitted:
    # Validation
    errors = []
    if not description.strip():
        errors.append("Please enter a description.")
    if amount is None or amount < 0:
        errors.append("Please enter a valid amount.")
    
    if errors:
        for err in errors:
            st.error(err)
    else:
        payload = build_payload(description.strip(), amount, category, expense_date)
        
        with st.spinner("Analyzing expense against policy..."):
            result = call_api(payload)

        if result.get("ok"):
            data = result["data"]
            decision = data.get("decision", "").lower()
            reason = data.get("reason") or data.get("explanation") or data.get("message") or "No detailed explanation provided."

            # Determine styling based on decision
            if decision in ("approve", "approved"):
                css_class = "result-approved"
                icon = "✅"
                title = "Approved"
            elif decision in ("flag", "flagged", "reject", "denied", "decline"):
                css_class = "result-flagged"
                icon = "🚩"
                title = "Flagged for Review"
            else:
                css_class = "result-neutral"
                icon = "ℹ️"
                title = "Analysis Complete"

            # Display Result Card
            st.markdown(
                f"""
                <div class='result-box {css_class}'>
                    <h3 style='margin:0; color: inherit;'>{icon} {title}</h3>
                    <p style='margin-top: 10px; font-size: 1.1rem;'>{reason}</p>
                </div>
                """,
                unsafe_allow_html=True
            )
            
        else:
            # User-friendly error with technical details
            st.error(f"⚠️ {result.get('message')}")
            with st.expander("See technical details"):
                st.json(result)
