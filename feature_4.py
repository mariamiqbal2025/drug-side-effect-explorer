import requests
import pandas as pd
import streamlit as st

num_to_sex = {0: "Unknown", 1: "Male", 2: "Female"}


@st.cache_data(ttl=86400)
def effects_by_sex(drug_name):
    url = "https://api.fda.gov/drug/event.json"
    params = {
        "search": f'patient.drug.openfda.generic_name:"{drug_name}"',
        "count": "patient.patientsex",
        "limit": 3,
    }
    response = requests.get(url, params=params)
    if response.status_code != 200:
        return None  # openFDA found nothing (or had a problem)
    sex_counts = pd.DataFrame(response.json()["results"])  # columns: term, count
    sex_counts["sex"] = sex_counts["term"].replace(num_to_sex)
    return sex_counts


def show(drug):
    st.header("Who reports it")
    sexes_data = effects_by_sex(drug)
    if sexes_data is None:
        st.error(f"No reports found for '{drug}'.")
    else:
        st.bar_chart(sexes_data, x="sex", y="count")