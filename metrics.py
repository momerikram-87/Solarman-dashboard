import pandas as pd
import numpy as np

def calculate_daily_metrics(df, installed_capacity_kwp):
    """
    Groups data by date and calculates daily statistics.
    """
    if df.empty:
        return pd.DataFrame()

    # If 'Etdy_ge1' (Daily Production) is available, we take the max value of the day.
    # Otherwise, we can integrate active power over time.
    # Let's check if Etdy_ge1 is in columns.
    
    # We group by date and aggregate
    daily = df.groupby('date').agg(
        total_generation_kwh=('Etdy_ge1', 'max'),
        total_consumption_kwh=('Etdy_use1', 'max'),
        total_battery_charge_kwh=('Etdy_cg1', 'max'),
        total_battery_discharge_kwh=('Etdy_dcg1', 'max'),
        peak_solar_power_w=('S_P_T', 'max'),
        peak_inverter_power_w=('INV_O_P_T', 'max'),
        max_pv1_volt=('DV1', 'max'),
        avg_pv1_volt=('DV1', 'mean'),
        max_pv2_volt=('DV2', 'max'),
        avg_pv2_volt=('DV2', 'mean'),
        battery_soc_max=('B_left_cap1', 'max'),
        battery_soc_min=('B_left_cap1', 'min'),
        battery_rated_capacity_ah=('BRC', 'max')
    ).reset_index()

    # Calculate capacity-normalized yield (Specific Yield: kWh/kWp)
    daily['specific_yield_kwh_kwp'] = daily['total_generation_kwh'] / installed_capacity_kwp
    
    return daily

def get_diurnal_profiles(df):
    """
    Groups data by hour to get average generation profiles.
    """
    if df.empty:
        return pd.DataFrame()
        
    # We only want to analyze hours between 5:00 and 19:00 for solar
    daylight = df[(df['hour'] >= 5) & (df['hour'] <= 19)]
    
    # Group by hour and calculate average power
    profile = daylight.groupby('hour').agg(
        avg_solar_power_w=('S_P_T', 'mean'),
        avg_inverter_power_w=('INV_O_P_T', 'mean'),
        avg_pv1_volt=('DV1', 'mean'),
        avg_pv2_volt=('DV2', 'mean'),
        avg_pv1_power_w=('DP1', 'mean'),
        avg_pv2_power_w=('DP2', 'mean')
    ).reset_index()
    
    return profile
