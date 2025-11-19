import pandas as pd
import streamlit as st
import plotly.express as px

# ---------- CONFIG ----------
st.set_page_config(
    page_title="Energy Dashboard",
    layout="wide"
)

# ---------- DATA LOADING & PREP ----------

@st.cache_data
def load_data():
    # Load your two files
    data1 = pd.read_csv("emdata_0CB815FD6C3C_1.csv", header=None)
    data2 = pd.read_csv("emdata_0CB815FD6C3C_2.csv", header=None)

    # Concatenate
    data = pd.concat([data1, data2], ignore_index=True)

    # Set your 52 column names EXACTLY as you used in the notebook
    data.columns = [
        "timestamp",
        "a_total_act_energy",
        "a_fund_act_energy",
        "a_total_act_ret_energy",
        "a_fund_act_ret_energy",
        "a_lag_react_energy",
        "a_lead_react_energy",
        "a_max_act_power",
        "a_min_act_power",
        "a_max_aprt_power",
        "a_min_aprt_power",
        "a_max_voltage",
        "a_min_voltage",
        "a_avg_voltage",
        "a_max_current",
        "a_min_current",
        "a_avg_current",
        "b_total_act_energy",
        "b_fund_act_energy",
        "b_total_act_ret_energy",
        "b_fund_act_ret_energy",
        "b_lag_react_energy",
        "b_lead_react_energy",
        "b_max_act_power",
        "b_min_act_power",
        "b_max_aprt_power",
        "b_min_aprt_power",
        "b_max_voltage",
        "b_min_voltage",
        "b_avg_voltage",
        "b_max_current",
        "b_min_current",
        "b_avg_current",
        "c_total_act_energy",
        "c_fund_act_energy",
        "c_total_act_ret_energy",
        "c_fund_act_ret_energy",
        "c_lag_react_energy",
        "c_lead_react_energy",
        "c_max_act_power",
        "c_min_act_power",
        "c_max_aprt_power",
        "c_min_aprt_power",
        "c_max_voltage",
        "c_min_voltage",
        "c_avg_voltage",
        "c_max_current",
        "c_min_current",
        "c_avg_current",
        "n_max_current",
        "n_min_current",
        "n_avg_current",
    ]

    # Convert timestamp → datetime (assuming seconds since epoch)
    data["dt"] = pd.to_datetime(data["timestamp"], unit="s", utc=True)
    data["dt"] = data["dt"].dt.tz_localize(None)  # drop timezone if not needed

    # Helper columns for selection
    data["date"] = data["dt"].dt.date
    data["year_week"] = data["dt"].dt.strftime("%Y-%U")
    data["year_month"] = data["dt"].dt.to_period("M").astype(str)
    data["hour"] = data["dt"].dt.floor("h")  # use 'h' not 'H'

    # Compute total phase energies (a + b + c)
    data["total_act_energy_abc"] = (
        data["a_total_act_energy"]
        + data["b_total_act_energy"]
        + data["c_total_act_energy"]
    )
    data["total_act_ret_energy_abc"] = (
        data["a_total_act_ret_energy"]
        + data["b_total_act_ret_energy"]
        + data["c_total_act_ret_energy"]
    )

    return data

data = load_data()

# Precomputed hourly summary (for fast plotting)
hourly = (
    data.groupby("hour")
    .agg(
        total_act_energy_abc=("total_act_energy_abc", "sum"),
        total_act_ret_energy_abc=("total_act_ret_energy_abc", "sum"),
    )
    .reset_index()
)

# Add helper columns ALSO to hourly for filtering
hourly["date"] = hourly["hour"].dt.date
hourly["year_week"] = hourly["hour"].dt.strftime("%Y-%U")
hourly["year_month"] = hourly["hour"].dt.to_period("M").astype(str)

# ---------- SIDEBAR CONTROLS ----------

st.sidebar.header("Filters")

view_by = st.sidebar.selectbox(
    "View by",
    options=["Day", "Week", "Month"],
    index=0,
)

if view_by == "Day":
    key_col = "date"
    options = sorted(hourly["date"].unique())
elif view_by == "Week":
    key_col = "year_week"
    options = sorted(hourly["year_week"].unique())
else:  # Month
    key_col = "year_month"
    options = sorted(hourly["year_month"].unique())

selected_period = st.sidebar.selectbox("Period", options)

# ---------- FILTERED DATA ----------

mask = hourly[key_col] == selected_period
hourly_sel = hourly.loc[mask].copy()

# Handle case where no data
if hourly_sel.empty:
    st.warning("No data for the selected period.")
    st.stop()

# Aggregate metrics for cards
total_active = hourly_sel["total_act_energy_abc"].sum()
total_return = hourly_sel["total_act_ret_energy_abc"].sum()
avg_active = hourly_sel["total_act_energy_abc"].mean()
avg_return = hourly_sel["total_act_ret_energy_abc"].mean()

# ---------- MAIN LAYOUT ----------

st.title("Energy Dashboard")

st.subheader(f"Trends for selected {view_by.lower()}: {selected_period}")

# --- KPI CARDS ---
col1, col2, col3, col4 = st.columns(4)

col1.metric("Total active energy", f"{total_active:,.2f}")
col2.metric("Total return energy", f"{total_return:,.2f}")
col3.metric("Avg active energy", f"{avg_active:,.2f}")
col4.metric("Avg return energy", f"{avg_return:,.2f}")

st.markdown("---")

# --- LINE CHART ---

# Melt hourly_sel to long format for plotly
plot_df = hourly_sel.melt(
    id_vars=["hour"],
    value_vars=["total_act_energy_abc", "total_act_ret_energy_abc"],
    var_name="metric",
    value_name="value",
)

metric_labels = {
    "total_act_energy_abc": "Total active energy (A+B+C)",
    "total_act_ret_energy_abc": "Total active return energy (A+B+C)",
}
plot_df["metric_label"] = plot_df["metric"].map(metric_labels)

fig = px.line(
    plot_df,
    x="hour",
    y="value",
    color="metric_label",
    markers=True,
    labels={
        "hour": "Time (hour)",
        "value": "Energy(kwh)",
        "metric_label": "Metric",
    },
    title="Hourly total active vs total active return energy",
)

st.plotly_chart(fig, use_container_width=True)

# Optional raw table
with st.expander("Show hourly data table"):
    st.dataframe(hourly_sel)
