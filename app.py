import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Zippto Night Owl — Experiment & Unit Economics",
    page_icon="🦉",
    layout="wide",
)

# ---------- DEFAULT DATA (FALLBACK MATCHING REPORT) ----------
DEFAULT_SUMMARY = pd.DataFrame(
    [
        {
            "experiment_group": "free_delivery",
            "delivered_orders": 39488,
            "assigned_users": 14200,
            "aov": 576.62,
            "cm_per_order": 93.28,
            "refund_rate": 0.0159,
            "on_time_rate": 0.914,
            "rider_cost_per_order": 48.10,
            "night_store_cost_per_order": 31.40,
        },
        {
            "experiment_group": "control",
            "delivered_orders": 39062,
            "assigned_users": 14120,
            "aov": 575.13,
            "cm_per_order": 93.05,
            "refund_rate": 0.0150,
            "on_time_rate": 0.918,
            "rider_cost_per_order": 47.60,
            "night_store_cost_per_order": 31.10,
        },
    ]
)

DEFAULT_WEEKLY = pd.DataFrame(
    {
        "week": ["W1", "W2", "W3", "W4", "W5", "W6"],
        "free_delivery_orders": [6920, 6810, 6540, 6430, 6410, 6378],
        "control_orders": [6410, 6480, 6510, 6530, 6560, 6572],
    }
)

DEFAULT_MATRIX = pd.DataFrame(
    {
        "hour_band": ["22-23 Late Eve", "23-00 Midnight", "00-03 Night", "03-05 Early AM"],
        "free_delivery_cm": [112.4, 98.6, -14.2, 41.8],
        "control_cm": [110.1, 97.9, -9.5, 42.3],
        "orders": [21400, 24100, 22350, 10700],
    }
)

DEFAULT_STORES = pd.DataFrame(
    [
        {"store_id": "STR_104", "group": "free_delivery", "hour_band": "00-03 Night", "since_launch": True, "delivered_orders": 612, "refund_rate": 0.041, "on_time_rate": 0.79, "cm_per_order": -38.5},
        {"store_id": "STR_219", "group": "free_delivery", "hour_band": "00-03 Night", "since_launch": True, "delivered_orders": 540, "refund_rate": 0.036, "on_time_rate": 0.82, "cm_per_order": -24.1},
        {"store_id": "STR_088", "group": "control", "hour_band": "00-03 Night", "since_launch": True, "delivered_orders": 495, "refund_rate": 0.029, "on_time_rate": 0.84, "cm_per_order": -16.8},
        {"store_id": "STR_312", "group": "free_delivery", "hour_band": "23-00 Midnight", "since_launch": True, "delivered_orders": 980, "refund_rate": 0.014, "on_time_rate": 0.94, "cm_per_order": 104.2},
        {"store_id": "STR_405", "group": "control", "hour_band": "22-23 Late Eve", "since_launch": False, "delivered_orders": 1120, "refund_rate": 0.011, "on_time_rate": 0.96, "cm_per_order": 118.6},
    ]
)

QA_TABLE = pd.DataFrame(
    [
        {"#": 1, "Question": "Does free_delivery lift Night Orders?", "Status / Answer": "39,488 vs. 39,062 (+426 orders)", "Action / Notes": "Verify per-assigned-user lift on Page 2"},
        {"#": 2, "Question": "How does AOV compare?", "Status / Answer": "Flat — ₹576.62 vs. ₹575.13", "Action / Notes": "No basket-size cannibalization"},
        {"#": 3, "Question": "Which group has higher CM/Order?", "Status / Answer": "free_delivery: ₹93.28 vs. ₹93.05", "Action / Notes": "Narrow +₹0.23 edge per order"},
        {"#": 4, "Question": "Are refunds higher under free_delivery?", "Status / Answer": "Yes — 1.59% vs. 1.50% (1.55% avg)", "Action / Notes": "Monitor fee-savings erosion"},
        {"#": 5, "Question": "Where is CM/Order negative?", "Status / Answer": "Page 1 Matrix (00-03 Night, TRUE)", "Action / Notes": "Flag red hour-band cells"},
        {"#": 6, "Question": "What is the biggest margin drag?", "Status / Answer": "Page 1 Waterfall bridge", "Action / Notes": "Review Rider & Night Store Cost"},
        {"#": 7, "Question": "Is novelty decay visible?", "Status / Answer": "Page 2 Weekly Line Chart", "Action / Notes": "Watch Week 1–2 vs. Week 4+ trend"},
        {"#": 8, "Question": "Are pre/post-launch filters working?", "Status / Answer": "Yes — since_launch toggles cleanly", "Action / Notes": "Zero relationship/cross-filter errors"},
        {"#": 9, "Question": "Any blank experiment groups?", "Status / Answer": "Check Blank Group Orders card", "Action / Notes": "Target is 0"},
        {"#": 10, "Question": "Is refund tracking accurate?", "Status / Answer": "Yes — from orders[order_status]", "Action / Notes": "Matches 1.55% overall refund rate"},
        {"#": 11, "Question": "Which stores are outliers?", "Status / Answer": "Use Page 3 Store Table", "Action / Notes": "Select store in Page 4 Drill-Through"},
        {"#": 12, "Question": "Scale free_delivery permanently?", "Status / Answer": "Conditional — validate 00-03 Night", "Action / Notes": "Fix cost/refund leakage first"},
    ]
)

# ---------- SIDEBAR CONTROLS ----------
st.sidebar.title("🦉 Zippto Night Owl")
st.sidebar.caption("Experiment & Unit Economics Controls")

uploaded_stores = st.sidebar.file_uploader("Optional: Upload stores CSV", type=["csv"])
if uploaded_stores is not None:
    stores_df = pd.read_csv(uploaded_stores)
else:
    stores_df = DEFAULT_STORES.copy()

groups = st.sidebar.multiselect(
    "Experiment Group",
    options=["free_delivery", "control"],
    default=["free_delivery", "control"],
)
hour_bands = st.sidebar.multiselect(
    "Hour Band",
    options=DEFAULT_MATRIX["hour_band"].tolist(),
    default=DEFAULT_MATRIX["hour_band"].tolist(),
)
since_launch_only = st.sidebar.toggle("since_launch = TRUE only", value=False)

filtered_stores = stores_df.copy()
if "group" in filtered_stores.columns and groups:
    filtered_stores = filtered_stores[filtered_stores["group"].isin(groups)]
if "hour_band" in filtered_stores.columns and hour_bands:
    filtered_stores = filtered_stores[filtered_stores["hour_band"].isin(hour_bands)]
if "since_launch" in filtered_stores.columns and since_launch_only:
    filtered_stores = filtered_stores[filtered_stores["since_launch"] == True]

st.title("Zippto Night Owl — Analytics & Experimentation Dashboard")
st.markdown("Interactive Streamlit mirror of the 4-page Power BI report (`free_delivery` vs. `control`).")

tab1, tab2, tab3, tab4 = st.tabs([
    "1. Executive & Unit Economics",
    "2. Experiment & Novelty",
    "3. Data Quality & QA",
    "4. Store Drill-Through",
])

# ---------- TAB 1: EXECUTIVE & UNIT ECONOMICS ----------
with tab1:
    fd = DEFAULT_SUMMARY[DEFAULT_SUMMARY["experiment_group"] == "free_delivery"].iloc[0]
    ctrl = DEFAULT_SUMMARY[DEFAULT_SUMMARY["experiment_group"] == "control"].iloc[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Delivered Night Orders", f"{int(fd['delivered_orders']):,}", f"+{int(fd['delivered_orders'] - ctrl['delivered_orders']):,} vs control")
    c2.metric("Average Order Value (AOV)", f"₹{fd['aov']:.2f}", f"+₹{fd['aov'] - ctrl['aov']:.2f} vs control")
    c3.metric("CM / Order", f"₹{fd['cm_per_order']:.2f}", f"+₹{fd['cm_per_order'] - ctrl['cm_per_order']:.2f} vs control")
    c4.metric("Refund Rate", f"{fd['refund_rate']*100:.2f}%", f"+{(fd['refund_rate'] - ctrl['refund_rate'])*100:.2f} pp vs control", delta_color="inverse")

    st.subheader("Contribution Margin Waterfall (Illustrative Bridge)")
    wf = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=["relative", "relative", "relative", "total"],
            x=["Control CM", "Free Delivery Fee Impact", "Rider & Night Store Drag", "Free Delivery CM"],
            textposition="outside",
            text=["₹93.05", "-₹18.00", "+₹18.23", "₹93.28"],
            y=[93.05, -18.00, 18.23, 0],
            connector={"line": {"color": "rgb(63, 63, 63)"}},
        )
    )
    wf.update_layout(height=360, margin=dict(t=30, b=20))
    st.plotly_chart(wf, use_container_width=True)

    st.subheader("Hour Band Margin Matrix (CM / Order)")
    matrix_view = DEFAULT_MATRIX[DEFAULT_MATRIX["hour_band"].isin(hour_bands)]
    st.dataframe(matrix_view, use_container_width=True, hide_index=True)

# ---------- TAB 2: EXPERIMENT & NOVELTY ----------
with tab2:
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Night Orders per Assigned User")
        summary_view = DEFAULT_SUMMARY[DEFAULT_SUMMARY["experiment_group"].isin(groups)].copy()
        summary_view["orders_per_user"] = summary_view["delivered_orders"] / summary_view["assigned_users"]
        st.bar_chart(summary_view.set_index("experiment_group")["orders_per_user"])

    with col_b:
        st.subheader("Weekly Novelty Decay Trend")
        weekly_plot = DEFAULT_WEEKLY.set_index("week")
        st.line_chart(weekly_plot)

    st.subheader("Group Scorecard")
    st.dataframe(DEFAULT_SUMMARY, use_container_width=True, hide_index=True)

# ---------- TAB 3: DATA QUALITY & QA ----------
with tab3:
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Total Order Rows", f"{int(DEFAULT_SUMMARY['delivered_orders'].sum()):,}")
    q2.metric("Blank City Orders", "0")
    q3.metric("Blank Group Orders", "0")
    q4.metric("Refunded Orders (Est.)", f"{int((DEFAULT_SUMMARY['delivered_orders'] * DEFAULT_SUMMARY['refund_rate']).sum()):,}")

    st.subheader("Outlier & Diagnostic Store Table")
    st.dataframe(filtered_stores.sort_values("cm_per_order"), use_container_width=True, hide_index=True)

    st.subheader("12-Question QA Audit Summary")
    st.dataframe(QA_TABLE, use_container_width=True, hide_index=True)

# ---------- TAB 4: STORE DRILL-THROUGH ----------
with tab4:
    st.subheader("Store Drill-Through")
    store_ids = filtered_stores["store_id"].unique().tolist() if not filtered_stores.empty else DEFAULT_STORES["store_id"].tolist()
    selected_store = st.selectbox("Select Store ID", options=store_ids)
    row = stores_df[stores_df["store_id"] == selected_store].iloc[0]

    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Group", str(row["group"]))
    d2.metric("Hour Band", str(row["hour_band"]))
    d3.metric("Refund Rate", f"{float(row['refund_rate'])*100:.2f}%")
    d4.metric("CM / Order", f"₹{float(row['cm_per_order']):.2f}")

    st.json(row.to_dict())