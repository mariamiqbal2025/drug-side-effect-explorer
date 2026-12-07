import streamlit as st

import feature_2
import feature_3
import feature_4
import feature_5
import feature_6

st.set_page_config(page_title="Drug Side-Effect Explorer", page_icon="💊", layout="wide")

st.title("💊 Drug Side-Effect Explorer")
st.warning(
    "**Disclaimer:** This website is a school project, not medical advice. "
    "The numbers come from reports sent to the FDA (openFDA). A report shows that "
    "someone noticed a side effect, not that the medicine caused it. "
    "Always talk to a doctor or pharmacist about your medicines."
)

drug = st.text_input("Type a medicine's generic name (for example: ibuprofen)", "ibuprofen")
drug = drug.strip().lower()

tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Top side effects",
    "Reports over time",
    "Who reports it",
    "Compare two medicines",
    "My side-effect log",
])

with tab2:
    if drug:
        feature_2.show(drug)
with tab3:
    if drug:
        feature_3.show(drug)
with tab4:
    if drug:
        feature_4.show(drug)
with tab5:
    feature_5.show()
with tab6:
    feature_6.show()