import os
import streamlit as st
from groq import Groq

st.set_page_config(
    page_title="Right Ride AI",
    page_icon="🚗",
    layout="wide",
)

BRAND_OPTIONS = [
    "No Preference (Open to All)",
    "Toyota",
    "Suzuki",
    "Honda",
    "Kia",
    "Hyundai",
    "Changan",
    "Daihatsu",
    "MG",
    "Haval",
    "BYD",
    "Nissan",
]

MODEL_OPTIONS = [
    "llama-3.3-70b-versatile",
    "openai/gpt-oss-20b",
]


def get_groq_api_key() -> str | None:
    """Read GROQ_API_KEY from Streamlit Secrets first, then environment variables."""
    try:
        if "GROQ_API_KEY" in st.secrets and st.secrets["GROQ_API_KEY"]:
            return str(st.secrets["GROQ_API_KEY"]).strip()
    except Exception:
        pass
    env_key = os.getenv("GROQ_API_KEY")
    return env_key.strip() if env_key else None


def build_prompt(preferences: dict) -> str:
    brands = ", ".join(preferences["brands"]) if preferences["brands"] else "Open to all brands"
    return f"""Evaluate the buyer's car preferences and give a structured, unbiased recommendation.

Buyer Preferences:
- Preferred Brands: {brands}
- Condition / Market: {preferences["condition"]}
- Budget: {preferences["budget_min"]:,} to {preferences["budget_max"]:,} {preferences["currency"]}
- Engine Displacement (CC): {preferences["engine_cc"]}
- Transmission: {preferences["transmission"]}
- Fuel / Powertrain: {preferences["fuel_type"]}
- Seating Capacity: {preferences["seating_capacity"]} seats
- Boot / Cargo Space Needed: {preferences["boot_space"]}
- Primary Driving Use: {preferences["primary_use"]}
- Key Priorities (ranked): {", ".join(preferences["priorities"]) if preferences["priorities"] else "Balanced"}
- Extra Notes: {preferences["notes"] or "None"}

Format the response with:
1. Top 3 Recommended Models (exact make/model, why it fits, and realistic trade-offs)
2. Quick Comparison Table (Model, Est. Segment Fit, Seating/Boot Fit, Main Risk)
3. Neutral Brand-Fanboy Reality Check (counter the most common biased advice for the selected brands)
4. Pre-Purchase Inspection Checklist (3-5 practical checks before paying)
"""


def main() -> None:
    st.title("🚗 Right Ride AI")
    st.caption(
        "Cut through brand-fanboy advice and match a car to your actual budget, "
        "engine CC, seating, and boot requirements."
    )

    api_key = get_groq_api_key()

    with st.sidebar:
        st.header("Configuration")
        selected_model = st.selectbox("Groq Model", MODEL_OPTIONS, index=0)
        temperature = st.slider("Creativity (Temperature)", 0.0, 1.0, 0.3, 0.1)

        if api_key:
            st.success("GROQ_API_KEY detected")
        else:
            st.warning("GROQ_API_KEY not found in Secrets or environment.")
            manual_key = st.text_input(
                "Temporary Groq API Key (session only)",
                type="password",
                help="For production on Streamlit Community Cloud, add GROQ_API_KEY in Advanced settings -> Secrets.",
            )
            if manual_key.strip():
                api_key = manual_key.strip()

    col1, col2 = st.columns(2)

    with col1:
        selected_brands = st.multiselect(
            "Brands to Consider",
            options=BRAND_OPTIONS,
            default=["Toyota", "Honda", "Suzuki", "Kia", "Hyundai", "Changan", "Daihatsu"],
        )
        condition = st.selectbox(
            "Condition",
            ["Used / Pre-owned", "Brand New", "Either (Used or New)"],
        )
        currency = st.selectbox("Budget Currency", ["PKR", "USD", "AED", "GBP", "EUR"])
        c_min, c_max = st.columns(2)
        budget_min = c_min.number_input("Minimum Budget", min_value=0, value=2500000, step=100000)
        budget_max = c_max.number_input("Maximum Budget", min_value=0, value=4500000, step=100000)
        engine_cc = st.selectbox(
            "Engine CC Preference",
            [
                "660cc (Kei / City)",
                "1000cc - 1300cc",
                "1500cc - 1600cc",
                "1800cc - 2000cc+",
                "Hybrid / EV Equivalent",
                "No Strict Preference",
            ],
        )

    with col2:
        seating_capacity = st.slider("Seating Capacity", min_value=2, max_value=8, value=5)
        boot_space = st.select_slider(
            "Boot / Luggage Space Required",
            options=[
                "Minimal (groceries / backpacks)",
                "Moderate (weekend bags)",
                "Large (family road trips / strollers)",
                "Extra Large (commercial / heavy cargo)",
            ],
            value="Moderate (weekend bags)",
        )
        transmission = st.selectbox("Transmission", ["Any", "Automatic / CVT / DCT", "Manual"])
        fuel_type = st.selectbox("Fuel Type", ["Petrol", "Hybrid", "Plug-in Hybrid / EV", "Diesel", "Any"])
        primary_use = st.selectbox(
            "Primary Driving Environment",
            ["City Commute", "Highway / Intercity", "Mixed City + Highway", "Rough / Rural Roads"],
        )

    priorities = st.multiselect(
        "What Matters Most to You?",
        [
            "Fuel Economy",
            "Resale Value",
            "Low Maintenance & Parts Availability",
            "Cabin Comfort & Features",
            "Safety Ratings",
            "Acceleration / Power",
        ],
        default=["Fuel Economy", "Low Maintenance & Parts Availability", "Resale Value"],
    )
    notes = st.text_area(
        "Extra Requirements or Dealbreakers",
        placeholder="Example: Needs ground clearance for speed breakers, rear AC vents, no CVT complaints...",
    )

    if st.button("Find My Right Ride", type="primary", use_container_width=True):
        if not api_key:
            st.error(
                "Missing Groq API key. Add `GROQ_API_KEY` to Streamlit Community Cloud "
                "Advanced settings → Secrets, or enter a temporary key in the sidebar."
            )
            return

        if budget_max < budget_min:
            st.error("Maximum budget cannot be lower than minimum budget.")
            return

        preferences = {
            "brands": selected_brands,
            "condition": condition,
            "currency": currency,
            "budget_min": budget_min,
            "budget_max": budget_max,
            "engine_cc": engine_cc,
            "seating_capacity": seating_capacity,
            "boot_space": boot_space,
            "transmission": transmission,
            "fuel_type": fuel_type,
            "primary_use": primary_use,
            "priorities": priorities,
            "notes": notes.strip(),
        }

        system_prompt = (
            "You are Right Ride AI, an impartial automotive buying advisor. "
            "Do not favor any single brand out of loyalty. Clearly separate verified "
            "mechanical trade-offs from owner myths, explicitly flag when a budget or "
            "CC target conflicts with seating/boot requirements, and note that exact "
            "pricing and trim availability should be verified locally before purchase."
        )

        client = Groq(api_key=api_key)

        st.divider()
        st.subheader("Recommendation")

        try:
            stream = client.chat.completions.create(
                model=selected_model,
                temperature=temperature,
                stream=True,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": build_prompt(preferences)},
                ],
            )

            def token_generator():
                for chunk in stream:
                    delta = chunk.choices[0].delta.content if chunk.choices else None
                    if delta:
                        yield delta

            st.write_stream(token_generator())
        except Exception as exc:
            st.error(f"Groq API request failed: {exc}")


if __name__ == "__main__":
    main()
