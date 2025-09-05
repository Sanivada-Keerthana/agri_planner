import streamlit as st
import pandas as pd
import numpy as np
from utils.crop_data import initialize_crop_database

import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="Crop Database", page_icon="🌱", layout="wide")

st.title("🌱 Crop Database Management")
st.markdown("Configure crop parameters including profit, cost, risk factors, and growing requirements.")

# Initialize crop database if not exists
if 'crop_database' not in st.session_state:
    st.session_state.crop_database = initialize_crop_database()
    st.dataframe(st.session_state.crop_database)
    
    soil_mapping = {
    "Groundnut": "Sandy",
    "Paddy": "Clay",
    "Sunflower": "Loamy",
    "Redgram": "Loamy",
    "Maize": "Loamy",
    "Jowar": "Loamy",
    "Cotton": "Loamy",
    "Ragi": "Loamy",
    "Bajra": "Sandy",
    "Green Gram": "Loamy",
    "Black Gram": "Loamy",
    "Horse Gram": "Loamy",
    "Sesamum": "Sandy"
        }

    st.session_state.crop_database['soil_preference'] = st.session_state.crop_database['crop_name'].map(
        lambda x: soil_mapping.get(x, 'Loamy'))
    
st.header("Current Crop Database")
    
    # Display and edit crop database
st.subheader("Crop Parameters")
    
    # Create editable dataframe
edited_crops = st.data_editor(
        st.session_state.crop_database,
        use_container_width=True,
        num_rows="dynamic",
        column_config={
            "crop_name": st.column_config.TextColumn("Crop Name", required=True),
            "base_profit_per_ha": st.column_config.NumberColumn("Base Profit (/ha)", min_value=0, format="%.0f"),
            "cost_per_ha": st.column_config.NumberColumn("Cost (/ha)", min_value=0, format="%.0f"),
            "water_requirement": st.column_config.NumberColumn("Water Req. (mm)", min_value=0),
            "risk_factor": st.column_config.NumberColumn("Risk Factor", min_value=0.0, max_value=1.0, format="%.2f"),
            "yield_per_ha": st.column_config.NumberColumn("Yield (tons/ha)", min_value=0.0, format="%.1f"),
           
            "disease_resistance": st.column_config.NumberColumn("Disease Resistance", min_value=0.0, max_value=1.0, format="%.2f"),
            "climate_adaptability": st.column_config.NumberColumn("Climate Adaptability", min_value=0.0, max_value=1.0, format="%.2f"),


        },
        key="crop_editor"
    )
    
    # Update session state if data was edited
if not edited_crops.equals(st.session_state.crop_database):
    st.session_state.crop_database = edited_crops
    st.success("Crop database updated!")
    
    # Database statistics
st.subheader("Database Statistics")
col1, col2, col3, col4 = st.columns(4)
    
with col1:
    num_crops = len(st.session_state.crop_database)
    st.metric("Total Crops", num_crops)
    
with col2:
    avg_profit = st.session_state.crop_database['base_profit_per_ha'].mean()
    st.metric("Avg. Profit", f"{avg_profit:,.0f}/ha")
    
with col3:
    avg_risk = st.session_state.crop_database['risk_factor'].mean()
    st.metric("Avg. Risk", f"{avg_risk:.2f}")
    
with col4:
    total_water = st.session_state.crop_database['water_requirement'].sum()
    st.metric("Total Water", f"{total_water:,.0f} mm")


  

    
   

st.header("Crop Comparison Analysis")
    
    # Select crops to compare
selected_crops = st.multiselect(
        "Select crops to compare:",
        st.session_state.crop_database['crop_name'].tolist(),
        default=st.session_state.crop_database['crop_name'].tolist()[:3]
    )
    
if selected_crops:
        # Radar chart comparison
        # st.subheader("Performance Radar Chart")
        # radar_fig = create_crop_performance_radar(st.session_state.crop_database, selected_crops)
        # st.plotly_chart(radar_fig, use_container_width=True)
        
        # Detailed comparison table
        st.subheader("Detailed Comparison")
        
        comparison_data = st.session_state.crop_database[
            st.session_state.crop_database['crop_name'].isin(selected_crops)
        ].copy()
        
        # Calculate derived metrics
        comparison_data['net_profit_per_ha'] = comparison_data['base_profit_per_ha'] - comparison_data['cost_per_ha']
        comparison_data['profit_per_ton'] = comparison_data['base_profit_per_ha'] / comparison_data['yield_per_ha']
        comparison_data['risk_adjusted_return'] = comparison_data['net_profit_per_ha'] / (1 + comparison_data['risk_factor'])
        comparison_data['water_efficiency'] = comparison_data['base_profit_per_ha'] / comparison_data['water_requirement']
        
        # Display metrics
        metrics_to_show = [
            'crop_name', 'net_profit_per_ha', 'profit_per_ton', 'risk_adjusted_return',
            'water_efficiency', 'disease_resistance', 'climate_adaptability'
        ]
        
        display_data = comparison_data[metrics_to_show].round(2)
        display_data.columns = [
            'Crop', 'Net Profit (/ha)', 'Profit (/ton)', 'Risk-Adj Return',
            'Water Efficiency', 'Disease Resistance', 'Climate Adaptability'
        ]
        
        st.dataframe(display_data, use_container_width=True)
        
        # Best performers analysis
        st.subheader("Best Performers by Category")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            best_profit_idx = comparison_data['net_profit_per_ha'].idxmax()
            best_profit_crop = comparison_data.loc[best_profit_idx, 'crop_name']
            best_profit_value = comparison_data.loc[best_profit_idx, 'net_profit_per_ha']
            st.metric(
                "🏆 Highest Net Profit",
                f"{best_profit_crop}",
                f"{best_profit_value:,.0f}/ha"
            )
        
        with col2:
            best_risk_idx = comparison_data['risk_adjusted_return'].idxmax()
            best_risk_crop = comparison_data.loc[best_risk_idx, 'crop_name']
            best_risk_value = comparison_data.loc[best_risk_idx, 'risk_adjusted_return']
            st.metric(
                "📊 Best Risk-Adjusted Return",
                f"{best_risk_crop}",
                f"{best_risk_value:,.0f}/ha"
            )
        
        with col3:
            best_water_idx = comparison_data['water_efficiency'].idxmax()
            best_water_crop = comparison_data.loc[best_water_idx, 'crop_name']
            best_water_value = comparison_data.loc[best_water_idx, 'water_efficiency']
            st.metric(
                "💧 Most Water Efficient",
                f"{best_water_crop}",
                f"{best_water_value:.2f}/mm"
            )
    
else:
    st.info("Select at least one crop to see comparison analysis.")

# Database management actions
st.header("Database Management")

col1, col2= st.columns(2)

with col1:
    if st.button("Reset to Defaults", type="secondary"):
        st.session_state.crop_database = initialize_crop_database()
        st.success("Database reset to default crops!")
        st.rerun()



with col2:
    if st.button("Validate Database", type="primary"):
        # Validation checks
        errors = []
        
        # Check for required columns
        required_cols = ['crop_name', 'base_profit_per_ha', 'cost_per_ha', 'water_requirement', 'risk_factor']
        missing_cols = [col for col in required_cols if col not in st.session_state.crop_database.columns]
        if missing_cols:
            errors.append(f"Missing columns: {', '.join(missing_cols)}")
        
        # Check for duplicate crop names
        if st.session_state.crop_database['crop_name'].duplicated().any():
            errors.append("Duplicate crop names found")
        
        # Check for valid ranges
        if (st.session_state.crop_database['risk_factor'] < 0).any() or (st.session_state.crop_database['risk_factor'] > 1).any():
            errors.append("Risk factors must be between 0 and 1")
        
        if (st.session_state.crop_database['base_profit_per_ha'] < 0).any():
            errors.append("Profits cannot be negative")
        
        if errors:
            for error in errors:
                st.error(error)
        else:
            st.success("✅ Database validation passed!")

# Navigation hint
if len(st.session_state.crop_database) > 0:
    st.success("✅ Crop database ready! You can now proceed to *Constraints* configuration.")
else:
    st.warning("⚠ Add at least one crop before proceeding to optimization.")