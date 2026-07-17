import os
import json
import pandas as pd
from datetime import datetime

def parse_single_file(file_path, device_sn):
    """
    Parses a single daily historical JSON file from Solarman.
    Flattens the parameter values and structures them as a pandas DataFrame.
    """
    with open(file_path, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except Exception as e:
            print(f"[-] Error loading {file_path}: {e}")
            return pd.DataFrame()

    if not data.get("success") or not data.get("paramDataList"):
        return pd.DataFrame()

    rows = []
    for entry in data["paramDataList"]:
        collect_time = entry.get("collectTime")
        if not collect_time:
            continue
            
        try:
            # Check if collect_time is Unix timestamp
            ts = int(collect_time)
            dt = datetime.fromtimestamp(ts)
        except ValueError:
            try:
                dt = datetime.strptime(collect_time, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                continue

        row = {
            "device_sn": device_sn,
            "timestamp": dt,
            "date": dt.strftime("%Y-%m-%d"),
            "hour": dt.hour,
            "time": dt.strftime("%H:%M:%S")
        }

        for item in entry.get("dataList", []):
            key = item.get("key")
            val = item.get("value")
            if key and val is not None and val != "":
                # Try to convert to float
                try:
                    row[key] = float(val)
                except ValueError:
                    row[key] = val  # Keep string if non-numeric

        rows.append(row)

    return pd.DataFrame(rows)

def load_device_data(data_dir, device_sn):
    """
    Loads and concatenates all daily JSON files for a specific device.
    """
    device_path = os.path.join(data_dir, device_sn)
    if not os.path.exists(device_path):
        print(f"[-] Path does not exist: {device_path}")
        return pd.DataFrame()

    all_dfs = []
    files = sorted([f for f in os.listdir(device_path) if f.endswith(".json")])
    for f in files:
        file_path = os.path.join(device_path, f)
        # Skip small empty files (252 bytes)
        if os.path.getsize(file_path) < 1000:
            continue
            
        df = parse_single_file(file_path, device_sn)
        if not df.empty:
            all_dfs.append(df)

    if not all_dfs:
        return pd.DataFrame()

    result_df = pd.concat(all_dfs, ignore_index=True)
    result_df = result_df.sort_values(by="timestamp").reset_index(drop=True)
    return result_df
