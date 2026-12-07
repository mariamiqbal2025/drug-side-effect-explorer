import streamlit as st
import pandas as pd
import requests
import altair as alt

@st.cache_data(ttl=3600) #prevent repeated request over 3600s

# get fda reports
def get_fda(name):
    url = "https://api.fda.gov/drug/event.json"
    if name:
        params= {"count": "receivedate",
                 "search": f'patient.drug.openfda.generic_name:"{name}" OR patient.drug.openfda.brand_name:"{name}"'
                 } #for specific medication
    else:
        params= {"count": "receivedate"} #for all medication

    try:
        response = requests.get(url, params=params)
    except requests.exceptions.RequestException:
        return None
    
    if response.status_code == 200: #successful
        return response.json()["results"]
    elif response.status_code == 404:
        return [] #no results found
    else:
        return None

# process fda data
def process(data):
    processed = pd.DataFrame(data)
    processed["time"] = pd.to_datetime(processed["time"], format="%Y%m%d") 

    combined = processed.resample("MS", on="time")["count"].sum()
    done = combined.reset_index().rename(columns={"time": "month"})
    return done


# trend chart interface
st.title("FDA Reports Over Time")
st.caption("Explore monthly FDA adverse event reporting over time!") 
name = st.text_input("Medication name",
                     placeholder="Search a medication",
                     label_visibility="collapsed").strip()
searched = st.button("Search", use_container_width=True) 
reset = st.button("Reset", use_container_width=True) 


if "curr_name" not in st.session_state:
    st.session_state["curr_name"] = ""

if searched:
    if not name:
        st.error("Medication name cannot not be empty.")
        st.stop()
    else:
        st.session_state["curr_name"] = name

if reset:
    st.session_state["curr_name"] = ""


raw = get_fda(st.session_state["curr_name"])

if raw is None:
    st.error("FDA lookup unavailable") 
    get_fda.clear(st.session_state["curr_name"])
elif raw == []:
    st.warning("No results found.")
else:
    data = process(raw)
    # dynamic title
    st.subheader(f'Monthly Reports of :blue[{st.session_state["curr_name"] or "All Medications"}]')

    # making a chart with fixed axis
    chart = alt.Chart(data).mark_line().encode( 
        x=alt.X("month:T", title="Date"),
        y=alt.Y("count:Q", title="Number of Reports",
                scale=alt.Scale(domainMin=0))
    ).interactive(bind_x=True, bind_y=False)

    st.caption("Double click to reset the view.")
    st.altair_chart(chart)

