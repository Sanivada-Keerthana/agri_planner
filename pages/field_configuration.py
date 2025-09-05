import streamlit as st
import pandas as pd
import numpy as np



st.set_page_config(page_title="Field Configuration", page_icon="🏞", layout="wide")

st.title("🏞 Field Configuration")
st.markdown("Configure your farm fields with location, size, and soil characteristics.")

# Initialize session state for fields
if 'fields_data' not in st.session_state:
    st.session_state.fields_data = pd.DataFrame()
if 'fields_configured' not in st.session_state:
    st.session_state.fields_configured = False


if "Manual Entry" == "Manual Entry":
    st.header("Manual Field Entry")
    
    with st.form("field_entry_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            field_id = st.number_input("Field ID", min_value=1, value=1, step=1)
            area = st.number_input("Area (hectares)", min_value=0.1, value=10.0, step=0.1)
            
            district = st.text_input("District", value="Srikakulam") 
            season = st.selectbox("Season", ["Kharif", "Rabi"])
                
                
                
        
        with col2:
            soil_type = st.selectbox("Soil Type", ["Loamy", "Clay", "Sandy", "Silty"])
            irrigation_available = st.checkbox("Irrigation Available", value=True)
            drainage_quality = st.selectbox("Drainage Quality", ["Poor", "Fair", "Good", "Excellent"])
            slope = st.slider("Slope (%)", 0.0, 30.0, 2.0, 0.5)
        
        submitted = st.form_submit_button("Add Field")
        
        if submitted:
            # Check if field ID already exists
            if not st.session_state.fields_data.empty and field_id in st.session_state.fields_data['field_id'].values:
                st.error(f"Field ID {field_id} already exists!")
            else:
                new_field = pd.DataFrame({
                    'field_id': [field_id],
                    'area': [area],
                    'district':[district],
                    'season': [season],
                    'soil_type': [soil_type],
                    'irrigation_available': [irrigation_available],
                    'drainage_quality': [drainage_quality],
                    'slope': [slope]
                })
                
                if st.session_state.fields_data.empty:
                    st.session_state.fields_data = new_field
                else:
                    st.session_state.fields_data = pd.concat([st.session_state.fields_data, new_field], ignore_index=True)
                
                st.success(f"Field {field_id} added successfully!")
                st.session_state.fields_configured = True
                st.rerun()

# Display current fields
if not st.session_state.fields_data.empty:
    st.header("Current Field Configuration")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("Fields Data")
        
        # Allow editing of existing fields
        edited_data = st.data_editor(
            st.session_state.fields_data,
            num_rows="dynamic",
            use_container_width=True,
            key="fields_editor"
        )
        
        # Update session state if data was edited
        if not edited_data.equals(st.session_state.fields_data):
            st.session_state.fields_data = edited_data
            st.session_state.fields_configured = True
    
    with col2:
        st.subheader("Summary Statistics")
        
        total_area = st.session_state.fields_data['area'].sum()
        avg_area = st.session_state.fields_data['area'].mean()
        num_fields = len(st.session_state.fields_data)
        
        st.metric("Total Fields", num_fields)
        st.metric("Total Area", f"{total_area:.1f} ha")
        st.metric("Average Field Size", f"{avg_area:.1f} ha")
        
        # Soil type distribution
        soil_dist = st.session_state.fields_data['soil_type'].value_counts()
        st.write("*Soil Types:*")
        for soil, count in soil_dist.items():
            st.write(f"- {soil}: {count} fields")
        
        # Irrigation statistics
        irrigation_pct = (st.session_state.fields_data['irrigation_available'].sum() / num_fields) * 100
        st.write(f"*Irrigation:* {irrigation_pct:.0f}% of fields")
    
    # Field management actions
    st.subheader("Field Management")
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("Clear All Fields", type="secondary"):
            st.session_state.fields_data = pd.DataFrame()
            st.session_state.fields_configured = False
            st.rerun()
    with col2:
        if st.button("Validate Configuration", type="primary"):
            # Validation checks
            errors = []
            
            # Check for duplicate field IDs
            if st.session_state.fields_data['field_id'].duplicated().any():
                errors.append("Duplicate field IDs found")
            
            if st.session_state.fields_data['district'].str.strip().eq('').any():
                errors.append("All fields must have a district specified")

            valid_seasons = ["Kharif", "Rabi"]
            if (~st.session_state.fields_data['season'].isin(valid_seasons)).any():
                errors.append(f"Season must be one of: {', '.join(valid_seasons)}")
            # Check for positive areas
            if (st.session_state.fields_data['area'] <= 0).any():
                errors.append("All field areas must be positive")
            
            if errors:
                for error in errors:
                    st.error(error)
            else:
                st.success("✅ Field configuration is valid!")

else:
    st.info("No fields configured yet. Use one of the methods above to add fields to your farm.")

# Navigation hint
if st.session_state.fields_configured:
    st.success("✅ Fields configured! You can now proceed to *Crop Database* configuration.")
else:
    st.warning("⚠ Configure at least one field before proceeding to the next step.")