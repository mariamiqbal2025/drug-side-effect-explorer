import requests
import pandas as pd
import altair as alt
import streamlit as st
from datetime import date as dt
from symptoms import symptoms, symptom_mapping

st.set_page_config(page_title="Drug Side-Effect Explorer", page_icon="💊", layout="wide")

API_URL = "https://api.fda.gov/drug/event.json"
NUM_TO_SEX = {0: "Unknown", 1: "Male", 2: "Female"}


# ---------------------------------------------------------------- API helpers
@st.cache_data(ttl=86400)  # remember answers for 24 hours
def top_side_effects(drug_name, limit=10):
    """Feature 2 + 5: most reported side effects. Returns DataFrame(term, count) or None."""
    params = {
        "search": f'patient.drug.openfda.generic_name:"{drug_name}"',
        "count": "patient.reaction.reactionmeddrapt.exact",
        "limit": limit,
    }
    try:
        response = requests.get(API_URL, params=params, timeout=15)
    except requests.exceptions.RequestException:
        return None
    if response.status_code != 200:
        return None
    return pd.DataFrame(response.json()["results"])


@st.cache_data(ttl=86400)
def effects_by_sex(drug_name):
    """Feature 4: side-effect counts split by patient sex.
    Returns DataFrame(symptom, sex, count) or None."""
    rows = []
    for number, sex in NUM_TO_SEX.items():
        params = {
            "search": (f'patient.drug.openfda.generic_name:"{drug_name}" AND '
                       f'patient.patientsex:{number}'),
            "count": "patient.reaction.reactionmeddrapt.exact",
            "limit": 100,
        }
        try:
            response = requests.get(API_URL, params=params, timeout=15)
        except requests.exceptions.RequestException:
            continue
        if response.status_code != 200:
            continue  # openFDA found nothing for this group
        for result in response.json()["results"]:
            rows.append({"symptom": result["term"], "sex": sex, "count": result["count"]})
    if rows:
        return pd.DataFrame(rows)
    return None


@st.cache_data(ttl=3600)
def get_fda_over_time(name):
    """Feature 3: daily report counts.
    Returns (results, error). results is [] if none found, None on error."""
    base = {"count": "receivedate"}
    if name:
        base["search"] = (
            f'patient.drug.openfda.generic_name:"{name}" OR '
            f'patient.drug.openfda.brand_name:"{name}"'
        )
    last_error = "unknown error"
    # Try the biggest request first, then fall back to smaller ones.
    for limit in (26000, 1000, None):
        params = dict(base)
        if limit:
            params["limit"] = limit
        try:
            response = requests.get(API_URL, params=params, timeout=60)
        except requests.exceptions.RequestException as e:
            last_error = type(e).__name__
            continue
        if response.status_code == 200:
            return response.json()["results"], None
        if response.status_code == 404:
            return [], None
        last_error = f"HTTP {response.status_code}"
    return None, last_error


def process_over_time(data):
    df = pd.DataFrame(data)
    df["time"] = pd.to_datetime(df["time"], format="%Y%m%d")
    monthly = df.resample("MS", on="time")["count"].sum()
    return monthly.reset_index().rename(columns={"time": "month"})


@st.cache_data(ttl=3600)
def fda_check(med, symptom):
    """Feature 6: how often a symptom appears among a drug's FDA reports."""
    term = symptom_mapping.get(symptom, symptom)
    if term == "Other / Not listed":
        return "Unavailable"
    med = med.strip().lower()
    base = f'patient.drug.openfda.generic_name:"{med}"'
    params_match = {"search": f'{base} AND patient.reaction.reactionmeddrapt.exact:"{term}"', "limit": 1}
    params_total = {"search": base, "limit": 1}
    try:
        response_m = requests.get(API_URL, params=params_match, timeout=15)
        response_t = requests.get(API_URL, params=params_total, timeout=15)
    except requests.exceptions.RequestException:
        return None

    if response_t.status_code == 404:
        return "No matching reports found"  # drug itself not found
    if response_m.status_code == 404:
        return "No matching reports found"  # drug found, symptom never reported
    if response_m.status_code == 200 and response_t.status_code == 200:
        count_m = response_m.json()["meta"]["results"]["total"]
        count_t = response_t.json()["meta"]["results"]["total"]
        if count_t == 0:
            return "No matching reports found"
        # Compare as a proportion: popular drugs simply have more reports.
        percent = count_m / count_t * 100
        if percent >= 5:
            return "High"
        elif percent >= 4:
            return "Moderate"
        return "Low"
    return "Unavailable"


def display_fda(report):
    st.subheader("Has your side effect been reported to the FDA?")
    st.caption(
        "This proportion shows how frequently your symptom appears among "
        "FDA reports for this medication, not how likely you are to experience it."
    )
    if report in ["Low", "Moderate", "High"]:
        cols = st.columns(3)
        for col, level in zip(cols, ["Low", "Moderate", "High"]):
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


# ------------------------------------------------------------------ Home page
st.title("💊 Drug Side-Effect Explorer")
st.caption(
    "Reports show that a side effect was noticed, not that the drug caused it. "
    "Data comes from FDA adverse event reports via openFDA. This site is for "
    "education only and is not medical advice."
)

if "entries" not in st.session_state:
    st.session_state["entries"] = []

drug = st.text_input(
    "Type a drug's generic name (e.g. ibuprofen, not Advil)",
    "ibuprofen",
    key="drug",
)
drug_clean = drug.strip().lower()

tab_top, tab_time, tab_compare, tab_log = st.tabs(
    ["Top side effects", "Reports over time", "Compare two drugs", "My side-effect log"]
)

# ------------------------------------------------- Feature 2 + 4: top effects
with tab_top:
    if not drug_clean:
        st.info("Type a medicine's generic name above to get started.")
    else:
        data = top_side_effects(drug_clean)
        if data is None:
            st.error(f"No reports found for '{drug}'. Check the spelling or try the generic name.")
        else:
            st.subheader(f"Top 10 reported side effects: {drug}")
            st.bar_chart(data, x="term", y="count")

            sex_data = effects_by_sex(drug_clean)
            if sex_data is not None:
                # keep the 10 symptoms with the most reports from men and women combined
                top_m_f = sex_data[sex_data["sex"].isin(["Male", "Female"])]
                top_symptoms = top_m_f.groupby("symptom")["count"].sum().nlargest(10).index
                sex_data = sex_data[sex_data["symptom"].isin(top_symptoms)]
                st.subheader(f"Side effect reports by sex: {drug}")
                st.bar_chart(sex_data, x="symptom", y="count", color="sex")

# ------------------------------------------------------- Feature 3: over time
with tab_time:
    st.subheader("FDA reports over time")
    st.caption("Monthly FDA adverse event reports. Leave the box below empty to see all medications.")
    time_name = st.text_input("Medication (optional)", value=drug_clean, key="time_name").strip()

    raw, err = get_fda_over_time(time_name)
    if raw is None:
        st.error(f"FDA lookup unavailable ({err}).")
        get_fda_over_time.clear(time_name)  # don't keep a failed result cached
    elif raw == []:
        st.warning("No results found.")
    else:
        monthly = process_over_time(raw)
        st.markdown(f"Monthly reports of :blue[{time_name or 'All Medications'}]")
        chart = (
            alt.Chart(monthly)
            .mark_line()
            .encode(
                x=alt.X("month:T", title="Date"),
                y=alt.Y("count:Q", title="Number of Reports", scale=alt.Scale(domainMin=0)),
            )
            .interactive(bind_x=True, bind_y=False)
        )
        st.caption("Scroll to zoom, drag to pan, double click to reset the view.")
        st.altair_chart(chart, use_container_width=True)

# ------------------------------------------------------ Feature 5: compare
with tab_compare:
    st.subheader("Compare two drugs' side effects")
    st.caption(
        "Shown as each drug's share of the combined reports for a side effect, "
        "since popular drugs get more reports simply because more people take them."
    )
    c1, c2 = st.columns(2)
    with c1:
        drug_1 = st.text_input("First drug's generic name", key="cmp_1").strip().lower()
    with c2:
        drug_2 = st.text_input("Second drug's generic name", key="cmp_2").strip().lower()

    if drug_1 and drug_2:
        if drug_1 == drug_2:
            st.warning("Please enter two different drugs.")
        else:
            df_1 = top_side_effects(drug_1, 25)
            df_2 = top_side_effects(drug_2, 25)
            if df_1 is None or df_2 is None:
                st.error(f"No reports found for '{drug_1}' or '{drug_2}'. Check the spelling or try the generic name.")
            else:
                d1 = dict(zip(df_1["term"], df_1["count"]))
                d2 = dict(zip(df_2["term"], df_2["count"]))
                common = set(d1) & set(d2)
                if not common:
                    st.warning("These two drugs do not share any common top side effects.")
                else:
                    comparison = {}
                    for effect in common:
                        total = d1[effect] + d2[effect]
                        comparison[effect] = {
                            drug_1: d1[effect] / total * 100,
                            drug_2: d2[effect] / total * 100,
                        }
                    comparison_df = pd.DataFrame.from_dict(comparison, orient="index")
                    st.subheader("Common side effect comparison (%)")
                    st.bar_chart(comparison_df)

# ------------------------------------------------------- Feature 6: my log
with tab_log:
    st.subheader("My side-effect log")
    st.caption(
        "Write down side effects you've experienced. For privacy, nothing is saved "
        "on our end: your log disappears when you refresh the page, so download it to keep it."
    )

    log_name = st.text_input("Medication name", value=drug_clean, key="log_name",
                             placeholder="Type a drug's generic name")
    fda_label = st.selectbox("What did you experience", symptoms, key="log_symptom")
    if fda_label == "Other / Not listed":
        experience = st.text_input("Briefly describe your symptoms", key="log_custom")
        st.caption("FDA lookup is not available for custom symptoms.")
    else:
        experience = fda_label

    col1, col2 = st.columns(2)
    with col1:
        date = st.date_input("When did it start", max_value=dt.today(), key="log_date")
    with col2:
        time = st.time_input("Time", key="log_time")
    severity = st.slider("How severe was it", 0, 10, key="log_severity")
    logged = st.button("Add to log")

    if logged:
        if not log_name.strip():
            st.error("Medication name cannot be empty.")
        elif not experience.strip():
            st.error("Symptoms cannot be empty.")
        else:
            report = fda_check(log_name, fda_label)
            st.session_state["entries"].append({
                "Medication": log_name.strip(),
                "Side Effect": experience.strip(),
                "Date Started": date,
                "Time": time,
                "Severity": severity,
                "FDA Match": report if report else "Unavailable",
            })
            st.success("Side effect successfully logged!")
            display_fda(report)

    with st.expander("My side-effect history", expanded=True):
        if st.session_state["entries"]:
            for i, e in enumerate(st.session_state["entries"]):
                c_a, c_b = st.columns([6, 1])
                with c_a:
                    st.dataframe(pd.DataFrame([e]), hide_index=True)
                with c_b:
                    if st.button("Delete", key=f"delete_{i}"):
                        st.session_state["entries"].pop(i)
                        st.rerun()

            csv = pd.DataFrame(st.session_state["entries"]).to_csv(index=False)
            st.download_button(
                label="Download your side-effect record",
                data=csv,
                file_name="My_side_effects.csv",
                mime="text/csv",
            )
        else:
            st.caption("No side effects stored yet.")

  
