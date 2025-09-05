import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px

st.set_page_config(page_title="Constraints", page_icon="⚖", layout="wide")

st.title("⚖ Farm Constraints Configuration")
st.markdown("Set irrigation, budget, rotation rules, and other constraints for optimal crop planning.")

# Initialize constraints in session state
if 'constraints' not in st.session_state:
    st.session_state.constraints = {
        'irrigation_capacity': 1000.0,
        'total_budget': 50000.0,
        'rotation_rules': True,
        'max_same_crop_ratio': 0.4,
        'min_diversification': 0.3,
        'max_risk_exposure': 0.25,
        'required_crops': [],
        'forbidden_crops': [],
        'labor_capacity': 500,
        'storage_capacity': 1000.0
    }

# Check if prerequisites are met
fields_available = 'fields_data' in st.session_state and not st.session_state.fields_data.empty
crops_available = 'crop_database' in st.session_state and not st.session_state.crop_database.empty

if not fields_available or not crops_available:
    st.error("⚠ Please configure fields and crop database before setting constraints.")
    st.stop()

# Constraint configuration tabs
tab1, tab2, tab3 = st.tabs(["💧 Resource Constraints", "📊 Financial Constraints",  "📋 Summary"])

with tab1:
    st.header("Resource Constraints")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Water Management")
        
        # Calculate total field water requirement for reference
        total_area = st.session_state.fields_data['area'].sum()
        avg_water_req = st.session_state.crop_database['water_requirement'].mean()
        estimated_water_need = total_area * avg_water_req
        
        st.session_state.constraints['irrigation_capacity'] = st.number_input(
            "Total Irrigation Capacity (mm·ha)",
            min_value=0.0,
            value=st.session_state.constraints['irrigation_capacity'],
            step=100.0,
            help=f"Estimated need: {estimated_water_need:,.0f} mm·ha for average crops"
        )
        
        # Water source distribution
        st.subheader("Water Sources")
        water_sources = {
            'rainfall': st.slider("Rainfall dependency (%)", 0, 100, 40),
            'irrigation': st.slider("Irrigation systems (%)", 0, 100, 60),
        }
        
        # Normalize to 100%
        total_sources = sum(water_sources.values())
        if total_sources != 100:
            st.warning(f"Water sources sum to {total_sources}%, they should sum to 100%")
        
        # Water efficiency settings
        water_efficiency = st.slider(
            "Water Use Efficiency Factor", 
            0.5, 1.0, 0.8, 0.05,
            help="Efficiency of irrigation system (1.0 = perfect efficiency)"
        )
        
        st.session_state.constraints['water_efficiency'] = water_efficiency
    
    with col2:
        st.subheader("Labor Capacity")
        
        # Calculate estimated labor needs
        labor_per_ha = {
            'Wheat': 15, 'Rice': 25, 'Cotton': 35, 'Maize': 20, 'Pulses': 18
        }
        
        estimated_labor = sum(
            st.session_state.fields_data['area'].sum() * 
            labor_per_ha.get(crop, 20) for crop in st.session_state.crop_database['crop_name']
        ) / len(st.session_state.crop_database)
        
   
        # ...existing code...
        st.session_state.constraints['labor_capacity'] = st.number_input(
            
    "Labor Capacity",
    min_value=0,
    max_value=1000,
    value=int(st.session_state.constraints.get('labor_capacity', 100)),
    step=1  # <-- Make sure this is an integer
)
        
        # Labor distribution by season
        st.subheader("Seasonal Labor Distribution")
        labor_seasons = {
            'Planting': st.slider("Planting season (%)", 0, 100, 30),
            'Growing': st.slider("Growing season (%)", 0, 100, 20),
            'Harvesting': st.slider("Harvesting season (%)", 0, 100, 50),
        }
        
        # Storage capacity
        st.subheader("Storage Infrastructure")
        
        avg_yield = st.session_state.crop_database['yield_per_ha'].mean()
        estimated_storage = total_area * avg_yield
        
        st.session_state.constraints['storage_capacity'] = st.number_input(
            "Storage Capacity (tons)",
            min_value=0.0,
            value=float(st.session_state.constraints['storage_capacity']),
            step=100.0,
            help=f"Estimated need: {estimated_storage:,.0f} tons for average yields"
        )
    
    # Resource utilization visualization
    st.subheader("Resource Utilization Analysis")
    
    if st.button("Calculate Resource Requirements"):
        # Calculate requirements for each crop across all fields
        resource_data = []
        
        for _, crop in st.session_state.crop_database.iterrows():
            for _, field in st.session_state.fields_data.iterrows():
                water_need = crop['water_requirement'] * field['area']
                labor_need = labor_per_ha.get(crop['crop_name'], 20) * field['area']
                storage_need = crop['yield_per_ha'] * field['area']
                
                resource_data.append({
                    'Crop': crop['crop_name'],
                    'Field': field['field_id'],
                    'Water_Need': water_need,
                    'Labor_Need': labor_need,
                    'Storage_Need': storage_need,
                    'Area': field['area']
                })
        
        resource_df = pd.DataFrame(resource_data)
        
        # Aggregate by crop
        crop_totals = resource_df.groupby('Crop').agg({
            'Water_Need': 'sum',
            'Labor_Need': 'sum',
            'Storage_Need': 'sum',
            'Area': 'sum'
        }).reset_index()
        
        # Create resource requirement chart
        fig = go.Figure()
        
        crops = crop_totals['Crop']
        fig.add_trace(go.Bar(
            name='Water (mm·ha)',
            x=crops,
            y=crop_totals['Water_Need'],
            yaxis='y1'
        ))
        
        fig.add_trace(go.Bar(
            name='Labor (person-days)',
            x=crops,
            y=crop_totals['Labor_Need'],
            yaxis='y2'
        ))
        
        fig.update_layout(
            title="Resource Requirements by Crop (if all fields assigned)",
            xaxis_title="Crops",
            yaxis=dict(title="Water Requirement", side="left"),
            yaxis2=dict(title="Labor Requirement", side="right", overlaying="y"),
            barmode='group'
        )
        
        st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.header("Financial Constraints")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Budget Planning")
        
        # Calculate estimated costs
        avg_cost = st.session_state.crop_database['cost_per_ha'].mean()
        estimated_cost = total_area * avg_cost
        
        st.session_state.constraints['total_budget'] = st.number_input(
            "Total Available Budget (in rupees)",
            min_value=0.0,
            value=st.session_state.constraints['total_budget'],
            step=1000.0,
            help=f"Estimated cost: ${estimated_cost:,.0f} for average crops"
        )
        
        # Budget allocation
        st.subheader("Budget Allocation Guidelines")
        budget_allocation = {
            'seeds': st.slider("Seeds & Planting (%)", 0, 100, 25),
            'fertilizers': st.slider("Fertilizers (%)", 0, 100, 30),
            'pesticides': st.slider("Pesticides (%)", 0, 100, 15),
            'labor': st.slider("Labor costs (%)", 0, 100, 20),
            'equipment': st.slider("Equipment & Fuel (%)", 0, 100, 10),
        }
        
        total_allocation = sum(budget_allocation.values())
        if total_allocation != 100:
            st.warning(f"Budget allocation sums to {total_allocation}%, should be 100%")
        
        # Financial risk parameters
        st.subheader("Financial Risk Management")
        
        st.session_state.constraints['max_risk_exposure'] = st.slider(
            "Maximum Risk Exposure",
            0.0, 1.0, st.session_state.constraints['max_risk_exposure'], 0.05,
            help="Maximum acceptable average risk factor across all fields"
        )
        
        profit_volatility_tolerance = st.slider(
            "Profit Volatility Tolerance",
            0.0, 1.0, 0.3, 0.05,
            help="Tolerance for profit variability (higher = more risk tolerance)"
        )
        
        st.session_state.constraints['profit_volatility_tolerance'] = profit_volatility_tolerance
    
    with col2:
        st.subheader("Investment Priorities")
        
        # ROI requirements
        min_roi = st.number_input(
            "Minimum Required ROI (%)",
            min_value=0.0, max_value=100.0, value=15.0, step=1.0,
            help="Minimum return on investment percentage"
        )
        
        st.session_state.constraints['min_roi'] = min_roi / 100
        
        # Payback period
        max_payback = st.number_input(
            "Maximum Payback Period (years)",
            min_value=1, max_value=10, value=3, step=1,
            help="Maximum acceptable time to recover investment"
        )
        
        st.session_state.constraints['max_payback_period'] = max_payback
        
        # Financing options
        st.subheader("Financing Structure")
        
        financing = {
            'own_capital': st.slider("Own Capital (%)", 0, 100, 60),
            'bank_loan': st.slider("Bank Loans (%)", 0, 100, 30),
            'government_subsidy': st.slider("Government Subsidies (%)", 0, 100, 10),
        }
        
        st.session_state.constraints['financing'] = financing
        
        # Interest rates and terms
        if financing['bank_loan'] > 0:
            loan_interest = st.number_input(
                "Loan Interest Rate (%/year)",
                min_value=0.0, max_value=20.0, value=8.0, step=0.5
            )
            loan_term = st.number_input(
                "Loan Term (years)",
                min_value=1, max_value=15, value=5, step=1
            )
            
            st.session_state.constraints['loan_interest'] = loan_interest / 100
            st.session_state.constraints['loan_term'] = loan_term
    
    # Financial analysis
    st.subheader("Financial Feasibility Analysis")
    
    if st.button("Analyze Financial Constraints"):
        # Calculate financial metrics for each crop
        financial_analysis = []
        
        for _, crop in st.session_state.crop_database.iterrows():
            net_profit = (crop['base_profit_per_ha'] - crop['cost_per_ha']) 
      
            if crop['cost_per_ha'] > 0:
                roi = net_profit / crop['cost_per_ha']
            else:
                roi = float('-inf')
            payback_years = crop['cost_per_ha'] / (crop['base_profit_per_ha'] - crop['cost_per_ha']) if crop['base_profit_per_ha'] > crop['cost_per_ha'] else float('inf')
            
            financial_analysis.append({
                'Crop': crop['crop_name'],
                'ROI': roi * 100,
                'Payback_Years': min(payback_years, 10),  # Cap at 10 years for display
                'Net_Profit': crop['base_profit_per_ha'] - crop['cost_per_ha'],
                'Meets_ROI': roi >= st.session_state.constraints['min_roi'],
                'Meets_Payback': payback_years <= max_payback
            })
        
        financial_df = pd.DataFrame(financial_analysis)


        
        # Show feasible crops
        feasible_crops = financial_df[
            (financial_df['Meets_ROI']) & (financial_df['Meets_Payback'])
        ]['Crop'].tolist()
        
        if feasible_crops:
            st.success(f"✅ Financially feasible crops: {', '.join(feasible_crops)}")
        else:
            st.warning("⚠ No crops meet both ROI and payback period constraints")
with tab3:
    st.header("Constraints Summary")
    
    # Resource constraints summary
    st.subheader("🔹 Resource Constraints")
    
    resource_summary = pd.DataFrame({
        'Resource': ['Irrigation Capacity', 'Labor Capacity', 'Storage Capacity'],
        'Available': [
            f"{st.session_state.constraints['irrigation_capacity']:,.0f} mm·ha",
            f"{st.session_state.constraints['labor_capacity']:,.0f} person-days",
            f"{st.session_state.constraints['storage_capacity']:,.0f} tons"
        ],
        'Efficiency Factor': [
            f"{st.session_state.constraints.get('water_efficiency', 0.8)*100:.0f}%",
            "100%",  # Assuming 100% labor efficiency
            "100%"   # Assuming 100% storage efficiency
        ]
    })
    
    st.dataframe(resource_summary, use_container_width=True)
    
    # Financial constraints summary
    st.subheader("🔹 Financial Constraints")
    
    financial_summary = pd.DataFrame({
        'Parameter': ['Total Budget', 'Minimum ROI', 'Maximum Risk Exposure', 'Maximum Payback Period'],
        'Value': [
            f"${st.session_state.constraints['total_budget']:,.0f}",
            f"{st.session_state.constraints.get('min_roi', 0.15)*100:.1f}%",
            f"{st.session_state.constraints['max_risk_exposure']*100:.1f}%",
            f"{st.session_state.constraints.get('max_payback_period', 3)} years"
        ]
    })
    
    st.dataframe(financial_summary, use_container_width=True)
    
    # Rotation and diversification summary
    st.subheader("🔹 Rotation & Diversification Rules")
    
    rotation_summary = {
        'Crop Rotation Enabled': '✅' if st.session_state.constraints['rotation_rules'] else '❌',
        'Max Same Crop Ratio': f"{st.session_state.constraints['max_same_crop_ratio']*100:.0f}%",
        'Min Diversification Index': f"{st.session_state.constraints['min_diversification']:.2f}",
        'Required Crops': ', '.join(st.session_state.constraints['required_crops']) or 'None',
        'Forbidden Crops': ', '.join(st.session_state.constraints['forbidden_crops']) or 'None'
    }
    
    for key, value in rotation_summary.items():
        st.write(f"{key}:** {value}")
    
    # Constraint validation
    st.subheader("🔹 Constraint Validation")
    
    validation_results = []
    
    # Check if total budget can cover minimum costs
    if fields_available and crops_available:
        min_cost_per_ha = st.session_state.crop_database['cost_per_ha'].min()
        total_area = st.session_state.fields_data['area'].sum()
        min_total_cost = min_cost_per_ha * total_area
        
        budget_adequate = st.session_state.constraints['total_budget'] >= min_total_cost
        validation_results.append({
            'Check': 'Budget Adequacy',
            'Status': '✅ Pass' if budget_adequate else '❌ Fail',
            'Details': f"Min cost: ${min_total_cost:,.0f}, Available: ${st.session_state.constraints['total_budget']:,.0f}"
        })
        
        # Check irrigation capacity
        min_water_per_ha = st.session_state.crop_database['water_requirement'].min()
        min_total_water = min_water_per_ha * total_area
        
        irrigation_adequate = st.session_state.constraints['irrigation_capacity'] >= min_total_water
        validation_results.append({
            'Check': 'Irrigation Adequacy',
            'Status': '✅ Pass' if irrigation_adequate else '❌ Fail',
            'Details': f"Min water: {min_total_water:,.0f} mm·ha, Available: {st.session_state.constraints['irrigation_capacity']:,.0f} mm·ha"
        })
        
        # Check diversification feasibility
        n_crops = len(st.session_state.crop_database)
        n_fields = len(st.session_state.fields_data)
        max_possible_diversity = min(n_crops, n_fields)
        
        if max_possible_diversity >= 2:
            max_entropy = -sum((1/max_possible_diversity) * np.log(1/max_possible_diversity) for _ in range(max_possible_diversity))
            diversification_feasible = st.session_state.constraints['min_diversification'] <= max_entropy
        else:
            diversification_feasible = st.session_state.constraints['min_diversification'] == 0
        
        validation_results.append({
            'Check': 'Diversification Feasibility',
            'Status': '✅ Pass' if diversification_feasible else '❌ Fail',
            'Details': f"Max possible crops: {max_possible_diversity}, Required entropy: {st.session_state.constraints['min_diversification']:.2f}"
        })
    
    if validation_results:
        validation_df = pd.DataFrame(validation_results)
        st.dataframe(validation_df, use_container_width=True)
        
        # Overall validation status
        all_passed = all('✅' in result['Status'] for result in validation_results)
        if all_passed:
            st.success("🎉 All constraint validations passed! Ready for optimization.")
        else:
            st.error("⚠ Some constraints may be infeasible. Please review and adjust.")
    
    # Export constraints
    st.subheader("🔹 Export Configuration")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("Export Constraints", type="secondary"):
            constraints_json = st.session_state.constraints
            st.download_button(
                label="Download JSON",
                data=str(constraints_json),
                file_name="farm_constraints.json",
                mime="application/json"
            )
    
    with col2:
        if st.button("Reset All Constraints", type="secondary"):
            # Reset to default values
            st.session_state.constraints = {
                'irrigation_capacity': 1000.0,
                'total_budget': 50000.0,
                'rotation_rules': True,
                'max_same_crop_ratio': 0.4,
                'min_diversification': 0.3,
                'max_risk_exposure': 0.25,
                'required_crops': [],
                'forbidden_crops': [],
                'labor_capacity': 500,
                'storage_capacity': 1000.0
            }
            st.success("Constraints reset to defaults!")
            st.rerun()

# Navigation hints
if all([fields_available, crops_available]):
    st.success("✅ All prerequisites met! You can now proceed to *Optimization*.")
else:
    missing = []
    if not fields_available:
        missing.append("Fields")
    if not crops_available:
        missing.append("Crops")
    st.warning(f"⚠ Configure {' and '.join(missing)} before optimization.")