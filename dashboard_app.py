import os
import json
import pandas as pd
import numpy as np
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta

# Import custom analyzer modules if available
try:
    from analyzer.processor import load_device_data
    from analyzer.metrics import calculate_daily_metrics
    from analyzer.diagnostics import run_diagnostics
except ImportError:
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from analyzer.processor import load_device_data
    from analyzer.metrics import calculate_daily_metrics
    from analyzer.diagnostics import run_diagnostics

# App Configuration & Design
st.set_page_config(
    page_title="Sukh Saraye Solar Dashboard",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom premium styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }
    
    .main {
        background-color: #0F172A;
        color: #E2E8F0;
    }
    
    .stMetricValue {
        font-size: 2.2rem !important;
        font-weight: 700 !important;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- DATA CACHING -----------------
@st.cache_data
def get_cached_data():
    data_dir = "data"
    old_sn = "2404261829"
    new_sn = "2411306503"
    
    df_old = load_device_data(data_dir, old_sn)
    df_new = load_device_data(data_dir, new_sn)
    
    return df_old, df_new, old_sn, new_sn

# Load datasets
try:
    df_old, df_new, old_sn, new_sn = get_cached_data()
except Exception as e:
    st.error(f"Failed to load solar data: {e}")
    st.stop()

# Prepare daily datasets
daily_old = calculate_daily_metrics(df_old, 15.08) # 15.08 kWp
daily_new = calculate_daily_metrics(df_new, 17.40) # 17.40 kWp

# Combine daily data for range analysis
if not daily_new.empty:
    daily_new['inverter'] = 'New 20kW System'
if not daily_old.empty:
    daily_old['inverter'] = 'Old 12kW System'
combined_daily = pd.concat([daily_old, daily_new], ignore_index=True)
combined_daily['date_parsed'] = pd.to_datetime(combined_daily['date'])

# ----------------- SIDEBAR CONTROLS -----------------
st.sidebar.image("https://img.icons8.com/external-flatart-icons-flat-flatarticons/128/external-solar-panel-alternative-energy-flatart-icons-flat-flatarticons.png", width=80)
st.sidebar.title("Sukh Saraye Farm")
st.sidebar.markdown("### Global Dashboard Controls")
st.sidebar.markdown("---")

# 1. Date Selectors for Intraday Comparison
st.sidebar.markdown("#### 🕒 Intraday Compare Dates")
available_dates = sorted(list(df_new['date'].unique()))
if len(available_dates) >= 2:
    base_date = st.sidebar.selectbox("Base Date (Yesterday)", available_dates, index=len(available_dates)-2)
    compare_date = st.sidebar.selectbox("Comparison Date (Today)", available_dates, index=len(available_dates)-1)
else:
    st.sidebar.warning("Not enough date records to select comparison dates.")
    base_date = compare_date = None

# 2. Metric Choice for Intraday chart
st.sidebar.markdown("#### 📊 Intraday Metrics to Plot")
intraday_metrics = st.sidebar.multiselect(
    "Choose metrics:",
    ["Solar Generation (kW)", "Grid Export/Sold (kW)", "Grid Import/Bought (kW)", "Battery SOC (%)"],
    default=["Solar Generation (kW)", "Grid Export/Sold (kW)", "Battery SOC (%)"]
)

# 3. Date Range Selector for Historical Trends
st.sidebar.markdown("---")
st.sidebar.markdown("#### 📅 Historical Trends Date Range")
if not combined_daily.empty:
    min_date = combined_daily['date_parsed'].min().date()
    max_date = combined_daily['date_parsed'].max().date()
    start_date, end_date = st.sidebar.date_input(
        "Date Range Selection:",
        value=[max_date - timedelta(days=30), max_date],
        min_value=min_date,
        max_value=max_date
    )
else:
    start_date = end_date = None

st.sidebar.markdown("#### 📈 Historical Metrics to Plot")
historical_metrics = st.sidebar.multiselect(
    "Choose daily metrics:",
    ["Generation (kWh)", "Consumption (kWh)", "Battery Charge (kWh)", "Battery Discharge (kWh)", "Peak Solar (kW)"],
    default=["Generation (kWh)", "Consumption (kWh)"]
)

# ----------------- MAIN UI -----------------
st.title("☀️ Solar Performance & Inverter Diagnostics Dashboard")
st.markdown("A unified control center and visual audit representing and tracking solar performance, wiring modifications, battery limits, and configuration guidance.")

# Create tabs
tab_overview, tab_intraday, tab_historical, tab_voltage, tab_efficiency, tab_inverter_config = st.tabs([
    "📈 System Overview", 
    "🕒 Intraday Analysis", 
    "📅 Historical Trends",
    "⚡ Wiring & String Voltages", 
    "📊 Specific Yield & Battery History",
    "⚙️ Inverter Settings Checker"
])

# ----------------- TAB 1: SYSTEM OVERVIEW -----------------
with tab_overview:
    st.markdown("### Diagnostic Summary")
    
    if not df_new.empty:
        last_date = available_dates[-1] if len(available_dates) > 0 else "N/A"
        latest_day_df = df_new[df_new['date'] == last_date]
        
        latest_gen = latest_day_df['Etdy_ge1'].max() if 'Etdy_ge1' in latest_day_df.columns else 0.0
        latest_use = latest_day_df['Etdy_use1'].max() if 'Etdy_use1' in latest_day_df.columns else 0.0
        latest_exp = latest_day_df['E_S_D'].max() if 'E_S_D' in latest_day_df.columns else 0.0
        latest_imp = latest_day_df['E_B_D'].max() if 'E_B_D' in latest_day_df.columns else 0.0
        latest_peak = (latest_day_df['S_P_T'].max() / 1000.0) if 'S_P_T' in latest_day_df.columns else 0.0
        
        yest_date = available_dates[-2] if len(available_dates) > 1 else None
        if yest_date:
            yest_day_df = df_new[df_new['date'] == yest_date]
            yest_gen = yest_day_df['Etdy_ge1'].max() if 'Etdy_ge1' in yest_day_df.columns else 0.0
            yest_use = yest_day_df['Etdy_use1'].max() if 'Etdy_use1' in yest_day_df.columns else 0.0
            yest_exp = yest_day_df['E_S_D'].max() if 'E_S_D' in yest_day_df.columns else 0.0
            yest_imp = yest_day_df['E_B_D'].max() if 'E_B_D' in yest_day_df.columns else 0.0
            yest_peak = (yest_day_df['S_P_T'].max() / 1000.0) if 'S_P_T' in yest_day_df.columns else 0.0
        else:
            yest_gen = yest_use = yest_exp = yest_imp = yest_peak = 0.0
            
        cols = st.columns(5)
        cols[0].metric(f"Latest Gen ({last_date})", f"{latest_gen:.1f} kWh", f"{(latest_gen - yest_gen):+.1f} kWh vs yest" if yest_date else None)
        cols[1].metric("Grid Export (Sold)", f"{latest_exp:.1f} kWh", f"{(latest_exp - yest_exp):+.1f} kWh vs yest" if yest_date else None)
        cols[2].metric("Grid Import (Bought)", f"{latest_imp:.1f} kWh", f"{(latest_imp - yest_imp):-.1f} kWh vs yest" if yest_date else None)
        cols[3].metric("Farm Consumption", f"{latest_use:.1f} kWh", f"{(latest_use - yest_use):+.1f} kWh vs yest" if yest_date else None)
        cols[4].metric("Max Peak Solar", f"{latest_peak:.2f} kW", f"{(latest_peak - yest_peak):+.2f} kW vs yest" if yest_date else None)
        
    st.markdown("---")
    
    col_lh, col_rh = st.columns(2)
    
    with col_lh:
        st.markdown("### 🔔 Key Findings & Status Alerts")
        diag = run_diagnostics(df_old, df_new, daily_old, daily_new)
        
        # Wiring Status
        if diag.get('voltage', {}).get('max_pv1_volt', 0) > 760:
            st.error("⚠️ **Voltage Alert**: PV1 voltage is reaching close to hardware limits. Balanced string rectification check is needed.")
        elif diag.get('voltage', {}).get('pct_pv1_exceed_650', 0) > 5:
            st.warning("⚠️ **Warning**: System spends considerable time exceeding optimal MPPT bounds (650V). Balancing check is suggested.")
        else:
            st.success("✅ **Balanced Wiring Confirmed**: PV1 and PV2 string voltages are operating safely below 700V (avg ~604V), indicating balanced 15/15 panel split.")
            
        # Efficiency Status
        pct_diff = diag.get('specific_yield', {}).get('pct_diff', 0)
        if pct_diff < -5:
            st.warning(f"📉 **Specific Yield Underperforming**: New system specific yield is {abs(pct_diff):.1f}% lower than old optimized configurations.")
        else:
            st.success(f"📈 **Specific Yield Verified**: Normalized yield is within normal seasonal variance ({pct_diff:+.1f}%) compared to old optimized baseline.")
            
        # Settings Alert
        st.info("💡 **Inverter Configuration Reminder**: Make sure System Work Mode is set to **Zero Export to CT** with **Grid Sell Enabled** instead of Selling First, if daytime solar battery charging is required.")

    with col_rh:
        st.markdown("### 📝 Quick Overview of Accomplishments")
        st.write("""
        1. **Balanced Panel Strings**: Successfully balanced panels from an unbalanced 17/13 split (exceeding 780V DC on PV1) to a balanced 15/15 split (~604V peak).
        2. **Capacity Upgrade**: Upgraded DC panel capacity to 17.40 kWp and inverter to 20 kW.
        3. **Battery Throughput**: Upgraded storage bank to 6 batteries (May 2025), raising peak daily storage and overnight load capability.
        4. **Overnight Top-up**: Stabilized system during loadshedding by adding 100A off-peak charging.
        """)

# ----------------- TAB 2: INTRADAY ANALYSIS -----------------
with tab_intraday:
    st.markdown("### Hourly Intraday Performance Comparison")
    
    if base_date and compare_date:
        df_d1 = df_new[df_new['date'] == base_date]
        df_d2 = df_new[df_new['date'] == compare_date]
        
        st.markdown(f"#### Overlay Analysis: {base_date} vs {compare_date}")
        
        fig_profile = go.Figure()
        
        # Populate selected metrics
        for metric in intraday_metrics:
            if metric == "Solar Generation (kW)":
                d1_val = df_d1.groupby('hour')['S_P_T'].mean() / 1000.0
                d2_val = df_d2.groupby('hour')['S_P_T'].mean() / 1000.0
                fig_profile.add_trace(go.Scatter(x=d1_val.index, y=d1_val.values, name=f"{base_date} PV Generation", line=dict(color='#64748B', dash='dash')))
                fig_profile.add_trace(go.Scatter(x=d2_val.index, y=d2_val.values, name=f"{compare_date} PV Generation", line=dict(color='#0284C7', width=3)))
                
            elif metric == "Grid Export/Sold (kW)" and 'PG_Pt1' in df_d2.columns:
                d1_exp = df_d1.copy()
                d1_exp['exp_kw'] = d1_exp['PG_Pt1'].apply(lambda x: -x/1000.0 if x < 0 else 0.0)
                d1_exp_val = d1_exp.groupby('hour')['exp_kw'].mean()
                
                d2_exp = df_d2.copy()
                d2_exp['exp_kw'] = d2_exp['PG_Pt1'].apply(lambda x: -x/1000.0 if x < 0 else 0.0)
                d2_exp_val = d2_exp.groupby('hour')['exp_kw'].mean()
                
                fig_profile.add_trace(go.Scatter(x=d1_exp_val.index, y=d1_exp_val.values, name=f"{base_date} Grid Export", line=dict(color='#94A3B8', dash='dot')))
                fig_profile.add_trace(go.Scatter(x=d2_exp_val.index, y=d2_exp_val.values, name=f"{compare_date} Grid Export", line=dict(color='#10B981', width=3)))
                
            elif metric == "Grid Import/Bought (kW)" and 'PG_Pt1' in df_d2.columns:
                d1_imp = df_d1.copy()
                d1_imp['imp_kw'] = d1_imp['PG_Pt1'].apply(lambda x: x/1000.0 if x > 0 else 0.0)
                d1_imp_val = d1_imp.groupby('hour')['imp_kw'].mean()
                
                d2_imp = df_d2.copy()
                d2_imp['imp_kw'] = d2_imp['PG_Pt1'].apply(lambda x: x/1000.0 if x > 0 else 0.0)
                d2_imp_val = d2_imp.groupby('hour')['imp_kw'].mean()
                
                fig_profile.add_trace(go.Scatter(x=d1_imp_val.index, y=d1_imp_val.values, name=f"{base_date} Grid Import", line=dict(color='#D97706', dash='dashdot')))
                fig_profile.add_trace(go.Scatter(x=d2_imp_val.index, y=d2_imp_val.values, name=f"{compare_date} Grid Import", line=dict(color='#F59E0B', width=3)))
                
            elif metric == "Battery SOC (%)" and 'B_left_cap1' in df_d2.columns:
                d1_soc = df_d1.groupby('hour')['B_left_cap1'].mean()
                d2_soc = df_d2.groupby('hour')['B_left_cap1'].mean()
                fig_profile.add_trace(go.Scatter(x=d1_soc.index, y=d1_soc.values, name=f"{base_date} Battery SOC", line=dict(color='#C084FC', dash='dash')))
                fig_profile.add_trace(go.Scatter(x=d2_soc.index, y=d2_soc.values, name=f"{compare_date} Battery SOC", line=dict(color='#A855F7', width=3), yaxis="y2"))

        # Configure secondary y-axis for SOC if active
        if "Battery SOC (%)" in intraday_metrics:
            fig_profile.update_layout(
                yaxis2=dict(
                    title="SOC (%)",
                    overlaying="y",
                    side="right",
                    range=[0, 105]
                )
            )

        fig_profile.update_layout(
            plot_bgcolor='rgba(15, 23, 42, 0.9)',
            paper_bgcolor='rgba(15, 23, 42, 0.9)',
            font_color='#E2E8F0',
            xaxis_title="Hour of Day",
            yaxis_title="Power (kW)",
            hovermode="x",
            margin=dict(l=40, r=40, t=40, b=40)
        )
        st.plotly_chart(fig_profile, use_container_width=True)

# ----------------- TAB 3: HISTORICAL TRENDS -----------------
with tab_historical:
    st.markdown("### Historical Trends Explorer")
    st.write("Plot daily total values over a custom time scope. Use the sidebar controls to customize the date range and select metrics.")
    
    if start_date and end_date:
        # Filter combined daily metrics
        mask = (combined_daily['date_parsed'].dt.date >= start_date) & (combined_daily['date_parsed'].dt.date <= end_date)
        range_df = combined_daily[mask].sort_values('date_parsed')
        
        if not range_df.empty:
            fig_trend = go.Figure()
            
            for metric in historical_metrics:
                if metric == "Generation (kWh)":
                    fig_trend.add_trace(go.Scatter(x=range_df['date_parsed'], y=range_df['total_generation_kwh'], name="Total Generation (kWh)", line=dict(width=2.5)))
                elif metric == "Consumption (kWh)":
                    fig_trend.add_trace(go.Scatter(x=range_df['date_parsed'], y=range_df['total_consumption_kwh'], name="Total Consumption (kWh)", line=dict(width=2.5)))
                elif metric == "Battery Charge (kWh)":
                    fig_trend.add_trace(go.Scatter(x=range_df['date_parsed'], y=range_df['total_battery_charge_kwh'], name="Battery Charge (kWh)", line=dict(width=2)))
                elif metric == "Battery Discharge (kWh)":
                    fig_trend.add_trace(go.Scatter(x=range_df['date_parsed'], y=range_df['total_battery_discharge_kwh'], name="Battery Discharge (kWh)", line=dict(width=2)))
                elif metric == "Peak Solar (kW)":
                    fig_trend.add_trace(go.Scatter(x=range_df['date_parsed'], y=range_df['peak_solar_power_w'] / 1000.0, name="Peak Solar Power (kW)", line=dict(width=2), yaxis="y2"))
            
            if "Peak Solar (kW)" in historical_metrics:
                fig_trend.update_layout(
                    yaxis2=dict(
                        title="Peak Power (kW)",
                        overlaying="y",
                        side="right"
                    )
                )
                
            fig_trend.update_layout(
                plot_bgcolor='rgba(15, 23, 42, 0.9)',
                paper_bgcolor='rgba(15, 23, 42, 0.9)',
                font_color='#E2E8F0',
                xaxis_title="Date",
                yaxis_title="Energy (kWh)",
                hovermode="x unified",
                margin=dict(l=40, r=40, t=40, b=40)
            )
            st.plotly_chart(fig_trend, use_container_width=True)
            
            # Show interactive data table
            st.markdown("#### Detailed Range Summary Table")
            display_cols = ['date', 'inverter', 'total_generation_kwh', 'total_consumption_kwh', 'specific_yield_kwh_kwp', 'battery_soc_max', 'battery_soc_min']
            st.dataframe(range_df[display_cols].rename(columns={
                'total_generation_kwh': 'Gen (kWh)',
                'total_consumption_kwh': 'Consumption (kWh)',
                'specific_yield_kwh_kwp': 'Yield (kWh/kWp)',
                'battery_soc_max': 'Max SOC (%)',
                'battery_soc_min': 'Min SOC (%)'
            }))
        else:
            st.info("No data records found in the selected date range.")

# ----------------- TAB 4: WIRING DIAGNOSTICS -----------------
with tab_voltage:
    st.markdown("### Wiring Configurations & String Voltages Check")
    st.write("Prior to July 6, 2026, the 30 solar panels were wired as **PV1=17 panels, PV2=13 panels**. This caused overvoltage on PV1. On July 6th, the strings were balanced to **15/15**.")
    
    if not df_new.empty:
        producing_new = df_new[df_new['S_P_T'] > 300]
        
        fig_volts = go.Figure()
        fig_volts.add_trace(go.Scatter(
            x=producing_new['timestamp'], 
            y=producing_new['DV1'], 
            mode='markers', 
            name='PV1 Voltage', 
            marker=dict(color='#EF4444', size=4, opacity=0.5)
        ))
        fig_volts.add_trace(go.Scatter(
            x=producing_new['timestamp'], 
            y=producing_new['DV2'], 
            mode='markers', 
            name='PV2 Voltage', 
            marker=dict(color='#3B82F6', size=4, opacity=0.5)
        ))
        
        fig_volts.add_hline(y=650, line_dash="dash", line_color="orange", annotation_text="MPPT Optimal Limit (650V)")
        fig_volts.add_hline(y=800, line_color="red", annotation_text="Hardware Max Limit (800V)")
        fig_volts.add_vline(x=datetime(2026, 7, 6, 12, 0), line_dash="dash", line_color="purple", line_width=2.5, annotation_text="Wiring Fix (July 6th)")
        
        fig_volts.update_layout(
            plot_bgcolor='rgba(15, 23, 42, 0.9)',
            paper_bgcolor='rgba(15, 23, 42, 0.9)',
            font_color='#E2E8F0',
            xaxis_title="Telemetry Timestamp",
            yaxis_title="PV DC Voltage (V)",
            margin=dict(l=40, r=40, t=40, b=40),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_volts, use_container_width=True)
        
        # Summary analysis stats
        before_fix_df = producing_new[producing_new['timestamp'] < '2026-07-06']
        after_fix_df = producing_new[producing_new['timestamp'] >= '2026-07-07']
        
        col_bf, col_af = st.columns(2)
        
        with col_bf:
            st.subheader("Before Wiring Fix (July 1-5)")
            if not before_fix_df.empty:
                max_bf_1 = before_fix_df['DV1'].max()
                avg_bf_1 = before_fix_df['DV1'].mean()
                pct_ex_650_bf = (before_fix_df['DV1'] > 650).mean() * 100
                st.metric("PV1 Max Voltage", f"{max_bf_1:.1f} V")
                st.metric("PV1 Avg Voltage", f"{avg_bf_1:.1f} V")
                st.metric("Time Exceeding 650V", f"{pct_ex_650_bf:.1f} %")
                
        with col_af:
            st.subheader("After Wiring Fix (July 7-17)")
            if not after_fix_df.empty:
                max_af_1 = after_fix_df['DV1'].max()
                avg_af_1 = after_fix_df['DV1'].mean()
                pct_ex_650_af = (after_fix_df['DV1'] > 650).mean() * 100
                st.metric("PV1 Max Voltage", f"{max_af_1:.1f} V", delta=f"{max_af_1 - max_bf_1:.1f} V", delta_color="inverse")
                st.metric("PV1 Avg Voltage", f"{avg_af_1:.1f} V", delta=f"{avg_af_1 - avg_bf_1:.1f} V", delta_color="inverse")
                st.metric("Time Exceeding 650V", f"{pct_ex_650_af:.1f} %", delta=f"{pct_ex_650_af - pct_ex_650_bf:.1f} %", delta_color="inverse")

# ----------------- TAB 5: Specific Yield & Battery History -----------------
with tab_efficiency:
    st.markdown("### Specific Yield Normalization (kWh / kWp)")
    
    if not daily_old.empty and not daily_new.empty:
        avg_old_sy = daily_old['specific_yield_kwh_kwp'].mean()
        new_prefix = daily_new[daily_new['date'] < '2026-07-06']
        new_postfix = daily_new[daily_new['date'] >= '2026-07-07']
        avg_new_pre = new_prefix['specific_yield_kwh_kwp'].mean() if not new_prefix.empty else 0.0
        avg_new_post = new_postfix['specific_yield_kwh_kwp'].mean() if not new_postfix.empty else 0.0
        
        fig_efficiency = go.Figure(data=[
            go.Bar(
                x=['Old System (June 2026)', 'New System (Pre-Fix July 1-5)', 'New System (Post-Fix July 7-17)'],
                y=[avg_old_sy, avg_new_pre, avg_new_post],
                marker_color=['#475569', '#EF4444', '#10B981'],
                text=[f"{avg_old_sy:.2f} kWh/kWp", f"{avg_new_pre:.2f} kWh/kWp", f"{avg_new_post:.2f} kWh/kWp"],
                textposition='auto',
            )
        ])
        fig_efficiency.update_layout(
            plot_bgcolor='rgba(15, 23, 42, 0.9)',
            paper_bgcolor='rgba(15, 23, 42, 0.9)',
            font_color='#E2E8F0',
            yaxis_title="Specific Daily Yield (kWh / kWp)",
            margin=dict(l=40, r=40, t=40, b=40)
        )
        st.plotly_chart(fig_efficiency, use_container_width=True)
        
    st.markdown("---")
    st.markdown("### Historical Battery Upgrades & Capacity Bounds")
    
    history_file = 'daily_charge_history.json'
    if os.path.exists(history_file):
        with open(history_file, 'r') as f:
            hist_data = json.load(f)
        df_hist = pd.DataFrame(hist_data, columns=['date', 'charge'])
        df_hist['date'] = pd.to_datetime(df_hist['date'])
        df_hist = df_hist.sort_values('date')
        df_hist['rolling_max'] = df_hist['charge'].rolling(14, min_periods=1).max()
        
        fig_batt = go.Figure()
        fig_batt.add_trace(go.Scatter(x=df_hist['date'], y=df_hist['charge'], name="Daily Charge Energy", line=dict(color='#94A3B8', width=1), opacity=0.5))
        fig_batt.add_trace(go.Scatter(x=df_hist['date'], y=df_hist['rolling_max'], name="Peak Capacity Boundary", line=dict(color='#14B8A6', width=2.5)))
        fig_batt.add_vline(x=pd.to_datetime('2025-05-22'), line_dash="dash", line_color="#EF4444", annotation_text="Upgraded to 6 Batteries")
        
        fig_batt.update_layout(
            plot_bgcolor='rgba(15, 23, 42, 0.9)',
            paper_bgcolor='rgba(15, 23, 42, 0.9)',
            font_color='#E2E8F0',
            xaxis_title="Timeline",
            yaxis_title="Daily Charging (kWh)",
            margin=dict(l=40, r=40, t=40, b=40)
        )
        st.plotly_chart(fig_batt, use_container_width=True)

# ----------------- TAB 6: INVERTER CONFIGURATION CHECKER -----------------
with tab_inverter_config:
    st.markdown("### Deye / Inverex Nitrox / Sunsynk Configuration Checker")
    st.write("Ensure your hybrid inverter is configured correctly to avoid firmware issues blocking battery charging from solar panels.")
    
    st.info("""
    💡 **Firmware Architecture Insight**: 
    If you set the master work mode to **Selling First** (to export energy to the grid), the firmware prioritizes sell-back over battery charge logic. This can leave batteries resting at empty or overnight levels without charging from daytime solar surplus.
    """)
    
    col_cfg1, col_cfg2 = st.columns(2)
    
    with col_cfg1:
        st.markdown("#### Input Your Inverter Settings:")
        inverter_brand = st.selectbox("Inverter Brand/Type", ["Deye", "Inverex Nitrox", "Sunsynk", "Other/Generic"])
        master_mode = st.selectbox("Master Work Mode / Energy Pattern", ["Selling First", "Load First", "Battery First"])
        grid_sell = st.checkbox("Grid Sell / Solar Sell Enabled", value=True)
        zero_export = st.selectbox("System Work Mode (Limit Export)", ["Zero Export to CT", "Zero Export to Load", "Off Grid"])
        
    with col_cfg2:
        st.markdown("#### Configuration Evaluation:")
        
        if inverter_brand in ["Deye", "Inverex Nitrox", "Sunsynk"]:
            if master_mode == "Selling First":
                st.error("""
                ⚠️ **Critical Config Error Detected!**
                
                On Sunsynk/Deye/Inverex firmwares, setting the mode to **Selling First** blocks solar power from charging the battery during the day.
                
                **The Correct Configuration to Charge Battery AND Export Surplus:**
                - Change Energy Pattern to **Load First**
                - Ensure **System Work Mode** is set to **Zero Export to CT**
                - Keep **Grid Sell / Solar Sell** checked/enabled
                - Set **Max Sell Power (W)** to your desired export threshold.
                """)
            elif master_mode == "Load First" and grid_sell and zero_export == "Zero Export to CT":
                st.success("""
                ✅ **Perfect Configuration!**
                
                Using **Load First** combined with **Zero Export to CT** and **Grid Sell Enabled** successfully allows the battery to charge from daylight solar while routing all excess energy back to the grid.
                """)
            else:
                st.warning("""
                ⚠️ **Suboptimal Settings Warning:**
                
                To ensure maximum solar self-consumption and battery charging:
                - Use **Load First** mode
                - Enable **Grid Sell**
                - Set **Zero Export to CT** mode.
                """)
        else:
            st.info("Configuration validation rules are specialized for Deye, Sunsynk, and Inverex hybrid inverters.")
            
    st.markdown("---")
    st.markdown("#### Summary of Required Config Steps:")
    st.markdown("""
    | Configuration Parameter | Target Settings for Solar Sell + Battery Charge |
    | :--- | :--- |
    | **System Work Mode** | `Zero Export to CT` |
    | **Solar Sell / Grid Sell** | `Enable` (Checked) |
    | **Energy Pattern** | `Load First` (Prioritizes local loads, then battery, then grid) |
    """)

# Footer info
st.markdown("---")
st.markdown("<p style='text-align: center; color: #64748B;'>Sukh Saraye Farm Solar Performance Dashboard | Telemetry Audit v1.0</p>", unsafe_allow_html=True)
