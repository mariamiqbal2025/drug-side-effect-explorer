import requests
import pandas as pd
import streamlit as st

#st.title("Compare Two Drugs' Side-Effect Explorer")
#st.caption("Reports show that a side effect was noticed, not that the drug caused it.")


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
    data = pd.DataFrame(response.json()["results"]) # columns: term, count
    return dict(zip(data["term"], data["count"]))

def show():
    st.header("Compare two medicines")

    drug_1 = st.text_input("Type first drug's generic name")
    drug_2 = st.text_input("Type second drug's generic name")
    if drug_1 and drug_2:
        data_1 = top_side_effects(drug_1.strip().lower())
        data_2 = top_side_effects(drug_2.strip().lower())

        if data_1 is None or data_2 is None:
            st.error(f"No reports found for '{drug_1}' or '{drug_2}. Check the spelling or try the generic name.")

        else:
            common_effects = set(data_1.keys()) & set(data_2.keys())
            if not common_effects:
                st.warning("These two drugs do not share any common side effects.")

            comparison = {}
            for effect in common_effects:
                drug_1_count = data_1[effect]
                drug_2_count = data_2[effect]

                total = drug_1_count + drug_2_count

                drug_1_percentage = drug_1_count/total * 100
                drug_2_percentage = drug_2_count/total * 100

                comparison[effect] = {
                    drug_1: drug_1_percentage,
                    drug_2: drug_2_percentage
                }

            comparison_df = pd.DataFrame.from_dict(comparison, orient="index")
            st.subheader(f"Common Side Effect Comparison")
            st.bar_chart(comparison_df)
