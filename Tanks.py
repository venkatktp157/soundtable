#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import streamlit as st
import pandas as pd
import numpy as np
from scipy.interpolate import RegularGridInterpolator
import os

#IF DEPLOYED FROM GITHUB-----------------------------------

# Base directory = folder where this script lives
base_dir = os.path.dirname(__file__)

# Data directory inside repo
data_dir = os.path.join(base_dir, "data")

# Available Tanks (must match the CSV filenames in /data folder)
available_tanks = ["HFO_TK_1P", "CGO_TK_6S", "BAL_TK_3S"]

# Function to get file paths
def get_tank_data_path(tank_id):
    return {
        "ullage_table": os.path.join(data_dir, f"ullage_table_{tank_id}.csv"),
        "volume_table": os.path.join(data_dir, f"volume_table_{tank_id}.csv"),
    }

# Function to compute corrected ullage and volume
def compute_corrected_ullage_volume(tank_id, ullage, list_, trim_):
    if tank_id not in available_tanks:
        return None, None, "Invalid tank selection"

    tank_paths = get_tank_data_path(tank_id)
    
    try:
        ullage_list_df = pd.read_csv(tank_paths["ullage_table"])
        ullage_trim_df = pd.read_csv(tank_paths["volume_table"])

        # Extract values
        ullage_values = ullage_list_df["ullage"].values
        list_values = np.array([float(col.replace("list_", "")) for col in ullage_list_df.columns[1:]])
        trim_values = np.array([float(col.replace("trim_", "")) for col in ullage_trim_df.columns[1:]])

        # Ensure inputs are within range
        if not (ullage_values.min() <= ullage <= ullage_values.max()):
            return None, None, f"Ullage out of range ({ullage_values.min()} to {ullage_values.max()})"
        if not (list_values.min() <= list_ <= list_values.max()):
            return None, None, f"List out of range ({list_values.min()} to {list_values.max()})"
        if not (trim_values.min() <= trim_ <= trim_values.max()):
            return None, None, f"Trim out of range ({trim_values.min()} to {trim_values.max()})"

        # Create interpolators
        ullage_list_interpolator = RegularGridInterpolator(
            (ullage_values, list_values), ullage_list_df.iloc[:, 1:].values, method="linear", bounds_error=False, fill_value=None
        )
        ullage_trim_interpolator = RegularGridInterpolator(
            (ullage_values, trim_values), ullage_trim_df.iloc[:, 1:].values, method="linear", bounds_error=False, fill_value=None
        )

        # Interpolate values
        ullage_correction = ullage_list_interpolator([[ullage, list_]])[0]
        if np.isnan(ullage_correction):
            return None, None, "Interpolation failed: Check input ranges"

        corrected_ullage = ullage + ullage_correction
        corrected_volume = ullage_trim_interpolator([[corrected_ullage, trim_]])[0]

        if np.isnan(corrected_volume):
            return None, None, "Interpolation failed: Check input ranges"

        return round(corrected_ullage, 2), round(corrected_volume, 2), None

    except Exception as e:
        return None, None, str(e)

# --- Streamlit UI ---
st.set_page_config(page_title="Tank Ullage Correction", layout="wide")

st.title("🚢 Tank Ullage Correction System")

# Select Tank
selected_tank = st.selectbox("Select Tank", available_tanks)

# Input fields
ullage = st.number_input("Enter Ullage (cm)", min_value=0.0, step=0.1)
list_ = st.number_input("Enter List (°) Range: -3.0 to 3.0", min_value=-3.0, max_value=3.0, step=0.1)
trim_ = st.number_input("Enter Trim (m) Range: -3.0 to 1.0" , min_value=-3.0, max_value=1.0, step=0.1)

# Button to compute values
if st.button("Compute Corrected Ullage & Volume"):
    corrected_ullage, corrected_volume, error = compute_corrected_ullage_volume(selected_tank, ullage, list_, trim_)

    if error:
        st.error(error)
    else:
        st.success("✅ Computation Successful!")
        st.write("### Corrected Values")
        st.write(f"**Corrected Ullage:** {corrected_ullage} cm")
        st.write(f"**Corrected Volume:** {corrected_volume} m³")

