
import streamlit as st
import pandas as pd
import numpy as np
from utils.crop_data import initialize_crop_database, get_default_crops
from utils.optimization import initialize_optimization_state

# Configure page
st.set_page_config(
    page_title="Agricultural Crop Planning with QAOA",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
def initialize_session_state():
    """Initialize all necessary session state variables"""
    if 'fields_configured' not in st.session_state:
        st.session_state.fields_configured = False
    
    if 'fields_data' not in st.session_state:
        st.session_state.fields_data = pd.DataFrame()
    
    if 'crop_database' not in st.session_state:
        st.session_state.crop_database = initialize_crop_database()
    
    if 'constraints' not in st.session_state:
        st.session_state.constraints = {
            'irrigation_capacity': 1000.0,
            'total_budget': 50000.0,
            'rotation_rules': True,
            'max_same_crop_ratio': 0.4,
            'labor_capacity': 100,
             'storage_capacity': 1000
        }

    
    if 'optimization_results' not in st.session_state:
        st.session_state.optimization_results = None
    
    if 'comparison_results' not in st.session_state:
        st.session_state.comparison_results = None

def main():
    initialize_session_state()
    
    # Header
    st.title("🌾 Agricultural Crop Planning with QAOA")
    st.markdown("""
    **Quantum-Inspired Optimization for Smart Farming**
    
    This application uses simulated Quantum Approximate Optimization Algorithm (QAOA) to solve 
    the combinatorial problem of optimal crop assignment across multiple fields.
    """)
    
    # Navigation instructions
    st.sidebar.title("Navigation Guide")
    st.sidebar.markdown("""
    **Step-by-step workflow:**
    
    1. **Field Configuration** - Define your fields
    2. **Crop Database** - Review and customize crop parameters
    3. **Constraints** - Set irrigation, budget, and rotation rules
    4. **Optimization** - Run QAOA and classical algorithms
    5. **Results Analysis** - Compare results and visualizations
    """)
    
   
    
    # Quick start section
    st.header("Quick Start")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🎯 Problem Overview")
        st.markdown("""
        **Objective:** Maximize expected profit while minimizing risk
        
        **Constraints:**
        - One crop per field
        - Irrigation capacity limits
        - Budget constraints
        - Crop rotation rules
        - Disease risk management
        
        **Methods Compared:**
        - QAOA (Quantum-inspired-simlated)
        - QAOA (Quantum)
        - Greedy Heuristic
        """)
    
    with col2:
        st.subheader("📊 Current Configuration")
        
        if st.session_state.fields_configured:
            total_area = st.session_state.fields_data['area'].sum()
            st.write(f"**Total Farm Area:** {total_area:.1f} hectares")
            st.write(f"**Number of Fields:** {len(st.session_state.fields_data)}")
            
            # Show field summary
            field_summary = st.session_state.fields_data.groupby('soil_type').agg({
                'area': 'sum',
                'field_id': 'count'
            }).rename(columns={'field_id': 'count'})
            
            st.write("**Fields by Soil Type:**")
            for soil_type, row in field_summary.iterrows():
                st.write(f"- {soil_type}: {row['count']} fields ({row['area']:.1f} ha)")
        else:
            st.info("Configure your fields to see summary statistics")
    
   
    
    col1, col2 = st.columns(2)
    
    
    with col1:
        st.subheader("Optimization Process")
        st.markdown("""
        **QAOA Steps:**
        1. Formulate QUBO problem
        2. Encode constraints as penalties
        3. Create parameterized quantum circuit
        4. Optimize variational parameters
        5. Extract optimal bitstring assignment
        
        **Classical Comparison:**
        - Greedy: Fast, locally optimal
        
        """)
    
    # Getting started
    st.header("🚀 Getting Started")
    st.markdown("""
    Use the sidebar navigation to proceed through the workflow:
    
    1. Start with **Field Configuration** to define your farm layout
    2. Review the **Crop Database** and adjust parameters if needed
    3. Set your **Constraints** (irrigation, budget, rotation rules)
    4. Run the **Optimization** algorithms
    5. Analyze **Results** with interactive visualizations
    """)
    
    
if __name__ == "__main__":
    main()



























# import streamlit as st
# import pandas as pd
# import numpy as np
# from utils.crop_data import initialize_crop_database, get_default_crops
# from utils.optimization import initialize_optimization_state

# # Configure page
# st.set_page_config(
#     page_title="Agricultural Crop Planning with QAOA",
#     page_icon="🌾",
#     layout="wide",
#     initial_sidebar_state="expanded"
# )

# # Initialize session state
# def initialize_session_state():
#     """Initialize all necessary session state variables"""
#     if 'fields_configured' not in st.session_state:
#         st.session_state.fields_configured = False
    
#     if 'fields_data' not in st.session_state:
#         st.session_state.fields_data = pd.DataFrame()
    
#     if 'crop_database' not in st.session_state:
#         st.session_state.crop_database = initialize_crop_database()
    
#     if 'constraints' not in st.session_state:
#         st.session_state.constraints = {
#             'irrigation_capacity': 1000.0,
#             'total_budget': 50000.0,
#             'rotation_rules': True,
#             'max_same_crop_ratio': 0.4,
#             'labor_capacity': 100,
#              'storage_capacity': 1000
#         }

    
#     if 'optimization_results' not in st.session_state:
#         st.session_state.optimization_results = None
    
#     if 'comparison_results' not in st.session_state:
#         st.session_state.comparison_results = None

# def main():
#     initialize_session_state()
    
#     # Header
#     st.title("🌾 Agricultural Crop Planning with QAOA")
#     st.markdown("""
#     *Quantum-Inspired Optimization for Smart Farming*
    
#     This application uses simulated Quantum Approximate Optimization Algorithm (QAOA) to solve 
#     the combinatorial problem of optimal crop assignment across multiple fields.
#     """)
    
#     # Navigation instructions
#     st.sidebar.title("Navigation Guide")
#     st.sidebar.markdown("""
#     *Step-by-step workflow:*
    
#     1. *Field Configuration* - Define your fields
#     2. *Crop Database* - Review and customize crop parameters
#     3. *Constraints* - Set irrigation, budget, and rotation rules
#     4. *Optimization* - Run QAOA and classical algorithms
#     5. *Results Analysis* - Compare results and visualizations
#     """)
    
   
    
#     # Quick start section
#     st.header("Quick Start")
    
#     col1, col2 = st.columns(2)
    
#     with col1:
#         st.subheader("🎯 Problem Overview")
#         st.markdown("""
#         *Objective:* Maximize expected profit while minimizing risk
        
#         *Constraints:*
#         - One crop per field
#         - Irrigation capacity limits
#         - Budget constraints
#         - Crop rotation rules
#         - Disease risk management
        
#         *Methods Compared:*
#         - QAOA (Quantum-inspired-simlated)
#         - QAOA (Quantum)
#         - Greedy Heuristic
#         """)
    
#     with col2:
#         st.subheader("📊 Current Configuration")
        
#         if st.session_state.fields_configured:
#             total_area = st.session_state.fields_data['area'].sum()
#             st.write(f"*Total Farm Area:* {total_area:.1f} hectares")
#             st.write(f"*Number of Fields:* {len(st.session_state.fields_data)}")
            
#             # Show field summary
#             field_summary = st.session_state.fields_data.groupby('soil_type').agg({
#                 'area': 'sum',
#                 'field_id': 'count'
#             }).rename(columns={'field_id': 'count'})
            
#             st.write("*Fields by Soil Type:*")
#             for soil_type, row in field_summary.iterrows():
#                 st.write(f"- {soil_type}: {row['count']} fields ({row['area']:.1f} ha)")
#         else:
#             st.info("Configure your fields to see summary statistics")
    
   
    
#     col1, col2 = st.columns(2)
    
    
#     with col1:
#         st.subheader("Optimization Process")
#         st.markdown("""
#         *QAOA Steps:*
#         1. Formulate QUBO problem
#         2. Encode constraints as penalties
#         3. Create parameterized quantum circuit
#         4. Optimize variational parameters
#         5. Extract optimal bitstring assignment
        
#         *Classical Comparison:*
#         - Greedy: Fast, locally optimal
        
#         """)
    
#     # Getting started
#     st.header("🚀 Getting Started")
#     st.markdown("""
#     Use the sidebar navigation to proceed through the workflow:
    
#     1. Start with *Field Configuration* to define your farm layout
#     2. Review the *Crop Database* and adjust parameters if needed
#     3. Set your *Constraints* (irrigation, budget, rotation rules)
#     4. Run the *Optimization* algorithms
#     5. Analyze *Results* with interactive visualizations
#     """)
    
    
# if __name__ == "_main_":
#     main()























