import pandas as pd
import numpy as np
import requests
import datetime
import streamlit as st


def initialize_crop_database():
    district = None
    season = None
    if st.session_state.fields_configured:
    # Pick first field's district & season (or allow user to select one)
        district = st.session_state.fields_data.loc[0, 'district']
        season = st.session_state.fields_data.loc[0, 'season']
    csv_path="utils/district_crop_detailsfinal.csv"
    crops_df = pd.read_csv(csv_path)
    required_cols = [
        'District', 'crop_name', 'season', 'cost_per_ha',
        'base_profit_per_ha', 'water_requirement',
        'yield_per_ha', 'disease_resistance', 'climate_adaptability','risk_factor'
    ]
    crops_df = crops_df[[col for col in required_cols if col in crops_df.columns]]
    
    if district:
        crops_df = crops_df[crops_df['District'].str.lower() == district.lower()]
    if season:
        crops_df = crops_df[crops_df['season'].str.lower() == season.lower()]
    crops_df.reset_index(drop=True, inplace=True)


    return pd.DataFrame(crops_df)

def get_default_crops():
    """Get list of default crop names"""
    return ['Wheat', 'Rice', 'Cotton', 'Maize', 'Pulses']

def calculate_adjusted_profit(crop_data, field_data):
    """Calculate adjusted profit based on field-crop compatibility"""
    adjusted_profits = {}
    
    for _, crop in crop_data.iterrows():
        crop_profits = []
        
        for _, field in field_data.iterrows():

            base_profit = crop['base_profit_per_ha']
            
            # Soil compatibility bonus/penalty
            soil_bonus = 1.2 if field['soil_type'] == crop['soil_preference'] else 0.9
            
            # Irrigation availability factor
            irrigation_factor = 1.0 if field['irrigation_available'] else 0.8
            
            # Climate adaptability factor (simplified)
            climate_factor = crop['climate_adaptability']
            
            # Calculate adjusted profit
            adjusted_profit = (base_profit *  irrigation_factor * climate_factor) 
            crop_profits.append(adjusted_profit)
        
        adjusted_profits[crop['crop_name']] = crop_profits
    
    return adjusted_profits

def calculate_field_crop_compatibility(crop_data, field_data):
    """Calculate compatibility matrix between fields and crops"""
    compatibility_matrix = np.zeros((len(field_data), len(crop_data)))
    
    for i, (_, field) in enumerate(field_data.iterrows()):
        for j, (_, crop) in enumerate(crop_data.iterrows()):
            compatibility = 0.5  # Base compatibility
            
            # Soil type compatibility
            # if field['soil_type'] == crop['soil_preference']:
            #     compatibility += 0.3
            
            # Irrigation compatibility
            water_stress = crop['water_requirement'] / 1000.0  # Normalize
            if field['irrigation_available']:
                compatibility += 0.2 * (1 - water_stress)
            else:
                compatibility -= 0.2 * water_stress
            
            # Climate adaptability
            compatibility += 0.2 * crop['climate_adaptability']
            
            # Disease resistance
            compatibility += 0.1 * crop['disease_resistance']
            
            compatibility_matrix[i, j] = max(0, min(1, compatibility))
    
    return compatibility_matrix

def get_crop_rotation_penalties(crop_assignments, previous_assignments=None):
    """Calculate penalties for crop rotation violations"""
    if previous_assignments is None:
        return np.zeros_like(crop_assignments)
    
    # Simple rotation penalty: same crop in same field gets penalty
    penalties = np.where(crop_assignments == previous_assignments, 0.2, 0.0)
    return penalties

def calculate_risk_adjusted_returns(profits, risks, risk_aversion=0.5):
    """Calculate risk-adjusted returns using mean-variance optimization"""
    expected_returns = np.array(profits)
    risk_penalties = risk_aversion * np.array(risks) * expected_returns
    return expected_returns - risk_penalties