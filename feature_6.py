import requests
import pandas as pd
import streamlit as st
from datetime import date as dt
from symptoms import symptoms, symptom_mapping

# st.title("Drug Side-Effect Explorer")
# st.caption("Reports show that a side effect was noticed, not that the drug caused it.")

# drug = st.text_input("Type a drug's generic name", "ibuprofen")


# @st.cache_data(ttl=86400)  # remember answers for 24 hours
# def top_side_effects(drug_name):
#     url = "https://api.fda.gov/drug/event.json"
#     params = {
#         "search": f'patient.drug.openfda.generic_name:"{drug_name}"',
#         "count": "patient.reaction.reactionmeddrapt.exact",
#         "limit": 10,
#     }
#     response = requests.get(url, params=params)
#     if response.status_code != 200:
#         return None  # openFDA found nothing (or had a problem)
#     return pd.DataFrame(response.json()["results"])  # columns: term, count


# if drug:
#     data = top_side_effects(drug.strip().lower())
#     if data is None:
#         st.error(f"No reports found for '{drug}'. Check the spelling or try the generic name.")
#     else:
#         st.subheader(f"Top 10 reported side effects: {drug}")
#         st.bar_chart(data, x="term", y="count")



# accesing fda data
def fda_check(med, symptom):
    term = symptom_mapping.get(symptom, symptom)
    if term == "Other / Not listed":
        return "Unavailable"
    
    else:
        url = "https://api.fda.gov/drug/event.json"
        params_match = {
            "search": f'patient.drug.openfda.generic_name:"{med}" AND patient.reaction.reactionmeddrapt.exact:"{term}"',
            "limit": 1
        }
        params_total = {
            "search": f'patient.drug.openfda.generic_name:"{med}"',
            "limit": 1
        }
        try:
            response_m = requests.get(url, params=params_match)
            response_t = requests.get(url, params=params_total)
        except requests.exceptions.RequestException:
            return None

        if response_m.status_code == 200 and response_m.status_code == 200: #successful
            data_m = response_m.json()
            count_m = data_m["meta"]["results"]["total"] #total matching cases
            data_t = response_t.json()
            count_t = data_t["meta"]["results"]["total"] #total cases
            #More widely used drugs are studied more and might have more FDA report so the 
            #number of cases merely cannot show the portion of reports mentionting this symptom
            percent = count_m / count_t * 100

            if percent >= 5:
                report = "High"
            elif percent >= 4:
                report = "Moderate"
            else:
                report = "Low"
            return report 
        
        elif response_m.status_code == 404: #no match
            return "No matching reports found"
        else:
            return "Unavailable"



# display FDA report
def display_fda(report):
    st.subheader("Has your side effect been reported to the FDA?")
    st.caption("This proportion shows how frequently your symptom appears among " \
    "FDA reports for this medication, not how likely you are to experience it.")

    if report in ["Low", "Moderate", "High"]:
        cols = st.columns(3)
        levels = ["Low", "Moderate", "High"]

        for col, level in zip(cols, levels):
            with col:
                if report == level:
                    st.progress(100)
                    st.markdown(f":blue[**{level}**]")
                else:
                    st.progress(0)
                    st.markdown(level)

    elif report is None:
        st.info("FDA lookup unavailable.")

    else:
        st.info(report)
        

    
# side-effect log interface
st.title("My Side-Effect Log")
st.caption("Write down side effects you've experienced while taking the medication.")

name = st.text_input("Medication name",
                     placeholder="Type a drug's generic name")
fda_label = st.selectbox("What did you experience", symptoms)
if fda_label == "Other / Not listed":
    experience = st.text_input("Briefly describe your symptoms")
    st.caption("FDA lookup is not available for custom symptoms.")
else:
    experience = fda_label

col1, col2 = st.columns(2)
with col1:
    date = st.date_input("When did it start",
                         max_value=dt.today()) 
with col2:
    time = st.time_input(" ")
severity = st.slider("How severe was it", 0, 10)
logged = st.button("Add to log") 



# logging response
if "entries" not in st.session_state:
    st.session_state["entries"] = []

if logged:
    if not name.strip():
        st.error("Medication name cannot not be empty.")
    elif not experience.strip():
        st.error("Symptoms cannot not be empty.")
        
    else:
        report = fda_check(name, fda_label)
        entry = {
            "Medication": name,
            "Side Effect": experience,
            "Date Started": date,
            "Time": time,
            "Severity": severity,
            "FDA Match": report
        }
        st.session_state["entries"].append(entry)
        st.success("Side-effect sucessfully logged!")
        display_fda(report)
# st.write(st.session_state["entries"])



# side-effect history
with st.expander("My Side-Effect History", 
                 expanded=False,
                 key="history", #gives expander a consistent identity
                 on_change="rerun" #track open/close state
                ):
    if st.session_state["entries"]:
        for i, e in enumerate(st.session_state["entries"]):
            col1, col2 = st.columns([6,1])
            with col1:
                entry_h = pd.DataFrame([e])
                st.dataframe(entry_h, hide_index=True)
            with col2: 
                # delete log
                deleted = st.button("Delete", key=f"delete_{i}")
                if deleted:
                    st.session_state["entries"].pop(i)
                    st.rerun()

        # download csv
        csv = pd.DataFrame(st.session_state["entries"]).to_csv(index=False)
        st.download_button(
            label="Download your side-effect record",
            data=csv,
            file_name="My_side_effects.csv",
            mime="text/csv"
        )

    else:
        st.caption("No side-effect stored yet.")

