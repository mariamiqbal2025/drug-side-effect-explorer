import requests
import pandas as pd
import streamlit as st

st.title("Drug Side-Effect Explorer")
st.caption("Reports show that a side effect was noticed, not that the drug caused it.")

drug = st.text_input("Type a drug's generic name", "ibuprofen")


@st.cache_data(ttl=86400)  # remember answers for 24 hours
def top_side_effects(drug_name):
    url = "https://api.fda.gov/drug/event.json"
    params = {
        "search": f'patient.drug.openfda.generic_name:"{drug_name}"',
        "count": "patient.reaction.reactionmeddrapt.exact",
        "limit": 10,
    }
    response = requests.get(url, params=params)
    if response.status_code != 200:
        return None  # openFDA found nothing (or had a problem)
    return pd.DataFrame(response.json()["results"])  # columns: term, count


if drug:
    data = top_side_effects(drug.strip().lower())
    if data is None:
        st.error(f"No reports found for '{drug}'. Check the spelling or try the generic name.")
    else:
        st.subheader(f"Top 10 reported side effects: {drug}")
        st.bar_chart(data, x="term", y="count")

# side-effect log
st.title("My Side-Effect Log")
st.caption("Write down side effects you've experienced while taking the medication.")

name = st.text_input("Medication name",
                     placeholder="Type a drug's generic name")
experience = st.text_input("What did you experience", 
                           placeholder="briefly describe your symptoms")
col1, col2 = st.columns(2)
with col1:
    date = st.date_input("When did it start") 
with col2:
    time = st.time_input(" ")
severity = st.slider("How severe was it", 0, 10)
logged = st.button("Add to log") 


if "entries" not in st.session_state:
    st.session_state["entries"] = []

if logged:
    entry = {
        "Medication": name,
        "Side effect": experience,
        "Date started": date,
        "Time": time,
        "Severity": severity
    }
    st.session_state["entries"].append(entry)
# st.write(st.session_state["entries"])

# side-effect history
with st.expander("My Side-Effect History", expanded=False):
    if st.session_state["entries"]:
        entry_h = pd.DataFrame(st.session_state["entries"])
        st.dataframe(entry_h)

        # download csv
        csv = entry_h.to_csv(index=False)
        st.download_button(
            label="Download your side-effect record",
            data=csv,
            file_name="My_side_effects.csv",
            mime="text/csv"
        )

    else:
        st.caption("No side-effect stored yet.")


 
    

