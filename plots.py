import os
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

def generate_report_plots(df_old, df_new, daily_old, daily_new, report_dir):
    os.makedirs(report_dir, exist_ok=True)
    plot_paths = {}

    # Set styles
    plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
    plt.rcParams['font.sans-serif'] = 'Arial'
    plt.rcParams['font.family'] = 'sans-serif'

    # 1. SPECIFIC YIELD COMPARISON (kWh/kWp)
    # We compare the average daily specific yield of the old inverter (June) and new inverter (July)
    if not daily_old.empty and not daily_new.empty:
        fig, ax = plt.subplots(figsize=(8, 5))
        
        avg_old = daily_old['specific_yield_kwh_kwp'].mean()
        avg_new = daily_new['specific_yield_kwh_kwp'].mean()
        
        bars = ax.bar(['Old System (12 kW AC, 15.08 kWp)', 'New System (20 kW AC, 17.40 kWp)'], 
                       [avg_old, avg_new], color=['#2c3e50', '#e74c3c'], width=0.5)
        
        ax.set_ylabel('Specific Daily Yield (kWh / kWp)', fontsize=12, fontweight='bold')
        ax.set_title('Normalized Performance Comparison (Specific Yield)', fontsize=14, fontweight='bold', pad=15)
        ax.set_ylim(0, max(avg_old, avg_new) * 1.2)
        
        # Add labels on top of bars
        for bar in bars:
            height = bar.get_height()
            ax.annotate(f'{height:.2f} kWh/kWp',
                        xy=(bar.get_x() + bar.get_width() / 2, height),
                        xytext=(0, 3),  # 3 points vertical offset
                        textcoords="offset points",
                        ha='center', va='bottom', fontsize=11, fontweight='bold')
            
        fig.tight_layout()
        path = os.path.join(report_dir, 'specific_yield_compare.png')
        fig.savefig(path, dpi=150)
        plt.close(fig)
        plot_paths['specific_yield'] = path

    # 2. DIURNAL POWER CURVES (kW vs. Hour)
    if not df_old.empty and not df_new.empty:
        # Get sunny days for typical profiles (yield > 60th percentile)
        q_old = daily_old['total_generation_kwh'].quantile(0.6)
        q_new = daily_new['total_generation_kwh'].quantile(0.6)
        
        sunny_dates_old = daily_old[daily_old['total_generation_kwh'] >= q_old]['date']
        sunny_dates_new = daily_new[daily_new['total_generation_kwh'] >= q_new]['date']
        
        profile_old = df_old[df_old['date'].isin(sunny_dates_old)].groupby('hour')['S_P_T'].mean() / 1000.0
        profile_new = df_new[df_new['date'].isin(sunny_dates_new)].groupby('hour')['S_P_T'].mean() / 1000.0
        
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.plot(profile_old.index, profile_old.values, label='Old System (15.08 kWp Panels, 12 kW Inverter)', color='#34495e', linewidth=3, marker='o')
        ax.plot(profile_new.index, profile_new.values, label='New System (17.40 kWp Panels, 20 kW Inverter)', color='#e74c3c', linewidth=3, marker='s')
        
        # Draw inverter clip line for old system
        ax.axhline(12.0, color='#34495e', linestyle='--', alpha=0.7, label='Old Inverter AC Limit (12 kW)')
        
        ax.set_xlabel('Hour of Day', fontsize=12, fontweight='bold')
        ax.set_ylabel('Solar Generation Power (kW)', fontsize=12, fontweight='bold')
        ax.set_title('Average Sunny Day Power Curve Overlay', fontsize=14, fontweight='bold', pad=15)
        ax.set_xticks(range(5, 20))
        ax.legend(fontsize=10, loc='upper left')
        ax.grid(True, linestyle=':', alpha=0.6)
        
        fig.tight_layout()
        path = os.path.join(report_dir, 'diurnal_profile.png')
        fig.savefig(path, dpi=150)
        plt.close(fig)
        plot_paths['diurnal_profile'] = path

    # 3. NEW INVERTER PV VOLTAGE PATHOLOGY
    if not df_new.empty:
        # We plot PV1 and PV2 voltages against hours of the day
        producing_new = df_new[df_new['S_P_T'] > 500]
        
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.scatter(producing_new['hour'] + producing_new['timestamp'].dt.minute/60.0, 
                   producing_new['DV1'], color='#e74c3c', alpha=0.4, s=8, label='PV1 String (17 Panels)')
        ax.scatter(producing_new['hour'] + producing_new['timestamp'].dt.minute/60.0, 
                   producing_new['DV2'], color='#3498db', alpha=0.4, s=8, label='PV2 String (13 Panels)')
        
        # Draw limits
        ax.axhline(650.0, color='darkorange', linestyle='--', linewidth=2, label='Inverter MPPT Limit (650V)')
        ax.axhline(800.0, color='red', linestyle='-', linewidth=2.5, label='Inverter Max Input Limit (800V)')
        
        ax.set_xlabel('Hour of Day', fontsize=12, fontweight='bold')
        ax.set_ylabel('PV String DC Voltage (V)', fontsize=12, fontweight='bold')
        ax.set_title('New Inverter (20 kW) String Voltage vs. Hardware Limits', fontsize=14, fontweight='bold', pad=15)
        ax.set_xlim(6, 18)
        ax.set_ylim(200, 855)
        ax.legend(fontsize=10, loc='lower left')
        ax.grid(True, linestyle=':', alpha=0.6)
        
        # Shade the MPPT range
        ax.axhspan(160, 650, color='green', alpha=0.07, label='Optimal MPPT Operating Range')
        
        fig.tight_layout()
        path = os.path.join(report_dir, 'pv_voltage_limits.png')
        fig.savefig(path, dpi=150)
        plt.close(fig)
        plot_paths['voltage_limits'] = path

    # 4. HISTORICAL BATTERY CAPACITY TRANSITION
    # Load daily charge history to plot the step-change in capacity
    history_file = 'daily_charge_history.json'
    if os.path.exists(history_file):
        with open(history_file, 'r') as f:
            history_data = json.load(f)
        
        hist_df = pd.DataFrame(history_data, columns=['date', 'charge'])
        hist_df['date'] = pd.to_datetime(hist_df['date'])
        hist_df = hist_df.sort_values('date')
        
        # Apply 7-day rolling max to show capacity boundaries
        hist_df['rolling_max'] = hist_df['charge'].rolling(14, min_periods=1).max()
        
        fig, ax = plt.subplots(figsize=(11, 5.5))
        ax.plot(hist_df['date'], hist_df['charge'], color='#7f8c8d', alpha=0.4, label='Daily Charge Energy')
        ax.plot(hist_df['date'], hist_df['rolling_max'], color='#1abc9c', linewidth=2.5, label='Peak Storage Cap (Rolling Max)')
        
        # Highlight transition
        upgrade_date = pd.to_datetime('2025-05-22')
        ax.axvline(upgrade_date, color='#e74c3c', linestyle='--', linewidth=2)
        ax.text(upgrade_date + pd.Timedelta(days=5), 5, 'Upgrade to 6 Batteries\n(May 22, 2025)', 
                color='#e74c3c', fontsize=10, fontweight='bold')
        
        ax.set_ylabel('Daily Charging Energy (kWh)', fontsize=12, fontweight='bold')
        ax.set_title('Historical Battery Throughput & Upgrade Timeline', fontsize=14, fontweight='bold', pad=15)
        ax.legend(fontsize=10, loc='upper left')
        ax.grid(True, linestyle=':', alpha=0.6)
        
        fig.tight_layout()
        path = os.path.join(report_dir, 'battery_upgrade_history.png')
        fig.savefig(path, dpi=150)
        plt.close(fig)
        plot_paths['battery_upgrade'] = path

    return plot_paths
