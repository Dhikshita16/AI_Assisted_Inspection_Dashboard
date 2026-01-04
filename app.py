import streamlit as st
from snowflake.snowpark import Session
import pandas as pd

# -------------------------------------------------
# Snowflake Session
# -------------------------------------------------
session = Session.builder.getOrCreate()

st.set_page_config(
    page_title="AI-Assisted Building Inspection",
    layout="wide"
)

st.title("🏠 AI-Assisted Building Inspection Workspace")

# =================================================
# SECTION 1 — SELECT PROPERTY
# =================================================
st.subheader("🏢 Select Property")

properties_df = session.sql("""
    SELECT PROPERTY_ID, ADDRESS, CITY, BUILD_STATUS
    FROM PROPERTIES
""").to_pandas()

if properties_df.empty:
    st.warning("No properties available.")
    st.stop()

property_labels = {
    f"{row.PROPERTY_ID} — {row.CITY} ({row.BUILD_STATUS})": row.PROPERTY_ID
    for _, row in properties_df.iterrows()
}

selected_property_label = st.selectbox(
    "Property",
    list(property_labels.keys())
)

property_id = property_labels[selected_property_label]

# =================================================
# SECTION 2 — SELECT ROOM
# =================================================
st.subheader("🚪 Select Room")

rooms_df = session.sql(f"""
    SELECT ROOM_ID, ROOM_TYPE
    FROM ROOMS
    WHERE PROPERTY_ID = '{property_id}'
""").to_pandas()

if rooms_df.empty:
    st.info("No rooms found for this property.")
    st.stop()

room_labels = {
    f"{row.ROOM_TYPE} ({row.ROOM_ID})": row.ROOM_ID
    for _, row in rooms_df.iterrows()
}

selected_room_label = st.selectbox(
    "Room",
    list(room_labels.keys())
)

room_id = room_labels[selected_room_label]

# =================================================
# SECTION 3 — INSPECTION HISTORY
# =================================================
st.subheader("📋 Inspection History")

inspections_df = session.sql(f"""
    SELECT
        INSPECTION_ID,
        INSPECTOR_NODE,
        INSPECTION_DATE
    FROM INSPECTIONS
    WHERE ROOM_ID = '{room_id}'
    ORDER BY INSPECTION_DATE DESC
""").to_pandas()

if inspections_df.empty:
    st.info("No inspections recorded for this room.")
else:
    st.dataframe(inspections_df, use_container_width=True)

# =================================================
# SECTION 4 — DEFECT CLASSIFICATION (TEXT-BASED)
# =================================================
st.subheader("🛠 Detected Defects (from Inspection Notes)")

defect_df = session.sql(f"""
    SELECT
        INSPECTION_ID,
        CASE
            WHEN LOWER(INSPECTOR_NODE) LIKE '%damp%'
              OR LOWER(INSPECTOR_NODE) LIKE '%leak%' THEN 'DAMP'
            WHEN LOWER(INSPECTOR_NODE) LIKE '%crack%' THEN 'CRACK'
            WHEN LOWER(INSPECTOR_NODE) LIKE '%wire%' THEN 'EXPOSED WIRING'
            ELSE 'NO MAJOR DEFECT'
        END AS DEFECT_TYPE
    FROM INSPECTIONS
    WHERE ROOM_ID = '{room_id}'
""").to_pandas()

st.dataframe(defect_df, use_container_width=True)

# =================================================
# SECTION 5 — ROOM RISK ASSESSMENT
# =================================================
st.subheader("⚠️ Room Risk Assessment")

risk_counts = defect_df["DEFECT_TYPE"].value_counts()

high_risk_defects = risk_counts.get("DAMP", 0) + risk_counts.get("EXPOSED WIRING", 0)

if high_risk_defects >= 2:
    room_risk = "HIGH"
elif high_risk_defects == 1:
    room_risk = "MEDIUM"
else:
    room_risk = "LOW"

col1, col2 = st.columns(2)
col1.metric("Room Risk Level", room_risk)
col2.metric("Inspection Count", len(defect_df))

# =================================================
# SECTION 6 — PROPERTY-LEVEL SUMMARY
# =================================================
st.subheader("📝 Plain-Language Inspection Summary")

summary_df = session.sql(f"""
    SELECT
        COUNT(*) AS TOTAL_INSPECTIONS,
        SUM(
            CASE
                WHEN LOWER(INSPECTOR_NODE) LIKE '%damp%'
                  OR LOWER(INSPECTOR_NODE) LIKE '%leak%' THEN 1
                ELSE 0
            END
        ) AS DAMP_COUNT,
        SUM(
            CASE
                WHEN LOWER(INSPECTOR_NODE) LIKE '%wire%' THEN 1
                ELSE 0
            END
        ) AS WIRING_COUNT
    FROM INSPECTIONS i
    JOIN ROOMS r ON i.ROOM_ID = r.ROOM_ID
    WHERE r.PROPERTY_ID = '{property_id}'
""").to_pandas()

if not summary_df.empty:
    row = summary_df.iloc[0]

    summary_text = (
        f"Property inspection analysis shows {int(row.TOTAL_INSPECTIONS)} inspections conducted. "
        f"Detected damp-related issues in {int(row.DAMP_COUNT)} cases and "
        f"exposed wiring in {int(row.WIRING_COUNT)} cases."
    )

    st.info(summary_text)

# =================================================
# FOOTER
# =================================================
st.markdown("---")
st.caption(
    "AI-assisted inspection using Snowflake SQL, "
    "text-based defect detection, risk aggregation, "
    "and explainable summaries."
)
