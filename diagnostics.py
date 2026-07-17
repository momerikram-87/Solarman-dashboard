import numpy as np

def run_diagnostics(df_old, df_new, daily_old, daily_new):
    findings = {}
    
    # 1. Specific Yield Comparison
    if not daily_old.empty and not daily_new.empty:
        mean_sy_old = daily_old['specific_yield_kwh_kwp'].mean()
        mean_sy_new = daily_new['specific_yield_kwh_kwp'].mean()
        pct_diff = ((mean_sy_new - mean_sy_old) / mean_sy_old) * 100
        
        # Calculate generation loss:
        # If new system (17.40 kWp) had old specific yield, it would generate:
        expected_generation = 17.40 * mean_sy_old
        actual_generation = daily_new['total_generation_kwh'].mean()
        loss_kwh_per_day = expected_generation - actual_generation
        
        findings['specific_yield'] = {
            'old_avg_kwh_kwp': mean_sy_old,
            'new_avg_kwh_kwp': mean_sy_new,
            'pct_diff': pct_diff,
            'loss_kwh_per_day': loss_kwh_per_day,
            'status': 'HEALTHY' if pct_diff >= -2 else 'UNDERPERFORMING'
        }
    
    # 2. Voltage limit checks
    if not df_new.empty:
        producing = df_new[df_new['S_P_T'] > 500]
        max_pv1 = producing['DV1'].max()
        avg_pv1 = producing['DV1'].mean()
        max_pv2 = producing['DV2'].max()
        avg_pv2 = producing['DV2'].mean()
        
        pv1_exceed_650 = (producing['DV1'] > 650).sum()
        pct_pv1_exceed = (pv1_exceed_650 / len(producing)) * 100 if len(producing) > 0 else 0
        
        mppt_violation = pct_pv1_exceed > 10
        hardware_danger = max_pv1 >= 760  # Within 5% of 800V limit
        
        findings['voltage'] = {
            'max_pv1_volt': max_pv1,
            'avg_pv1_volt': avg_pv1,
            'max_pv2_volt': max_pv2,
            'avg_pv2_volt': avg_pv2,
            'pct_pv1_exceed_650': pct_pv1_exceed,
            'mppt_violation': mppt_violation,
            'hardware_danger': hardware_danger,
            'status': 'DANGER' if hardware_danger else ('WARNING' if mppt_violation else 'HEALTHY')
        }
        
    # 3. Battery Stats
    if not df_new.empty:
        brc = df_new['BRC'].max()
        findings['battery'] = {
            'rated_capacity_ah': brc,
            'rated_capacity_kwh': brc * 51.2 / 1000 if brc else None,
            'status': 'OK'
        }
        
    return findings
