"""
Aim Lab Session Tracker - Streamlit App
Track and visualize Aim Labs training session data
"""

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import json
from typing import Optional, List, Dict
import os

# Custom parser function (moved from parser.py)
def parse_json_file(file_path: str) -> Optional[List[Dict]]:
    """
    Simplified version that formats accuracy with % and time without %
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if not isinstance(data, list):
            return None
        
        sessions = []
        
        for task in data:
            try:
                task_name = task.get('taskName')
                score = float(task.get('score', 0))
                date = task.get('endedAt') or task.get('create_date')
                
                display_value = "0.0"
                perf_str = task.get('performance')
                
                if perf_str:
                    try:
                        perf_data = json.loads(perf_str)
                        
                        # Check for avgTimeOn first
                        if 'avgTimeOn' in perf_data:
                            time_value = float(perf_data['avgTimeOn'])
                            display_value = f"{time_value:.1f}"
                        # Check for OTR
                        elif 'OTR' in perf_data:
                            otr_value = float(perf_data['OTR'])
                            display_value = f"{otr_value:.1f}%"
                        # Check for accuracy
                        elif 'accTotal' in perf_data:
                            acc_value = float(perf_data['accTotal'])
                            if acc_value <= 1:
                                display_value = f"{acc_value * 100:.1f}%"
                            else:
                                display_value = f"{acc_value:.1f}%"
                        elif 'accuracy' in perf_data:
                            acc_value = float(perf_data['accuracy'])
                            if acc_value <= 1:
                                display_value = f"{acc_value * 100:.1f}%"
                            else:
                                display_value = f"{acc_value:.1f}%"
                        # Check for accuracy array
                        elif 'accB' in perf_data and isinstance(perf_data['accB'], list):
                            acc_array = perf_data['accB']
                            valid_values = [float(x) for x in acc_array if x != 0 and x != "0" and float(x) > 0]
                            if valid_values:
                                avg_acc = sum(valid_values) / len(valid_values)
                                if avg_acc <= 1:
                                    display_value = f"{avg_acc * 100:.1f}%"
                                else:
                                    display_value = f"{avg_acc:.1f}%"
                                    
                    except (json.JSONDecodeError, ValueError, TypeError):
                        display_value = "0.0"
                
                session = {
                    'Task Name': task_name,
                    'Score': score,
                    'Accuracy/TimeOn': display_value,
                    'Date': date
                }
                
                sessions.append(session)
                
            except Exception:
                continue
        
        return sessions
        
    except Exception:
        return None
        
def parse_files(file_paths: List[str]) -> pd.DataFrame:
    """
    Parse multiple session files and combine them into a DataFrame.
    
    Args:
        file_paths: List of file paths to parse
        
    Returns:
        DataFrame containing all session data
    """
    all_sessions = []
    
    for file_path in file_paths:
        if file_path.endswith('.json'):
            sessions = parse_json_file(file_path)
            if sessions:
                all_sessions.extend(sessions)
    
    # Create DataFrame
    if all_sessions:
        df = pd.DataFrame(all_sessions)
        
        # Convert Date column to datetime
        if 'Date' in df.columns:
            df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        
        # Sort by date (newest first)
        if 'Date' in df.columns:
            df = df.sort_values('Date', ascending=False)
        
        return df
    else:
        return pd.DataFrame()

def get_statistics(df: pd.DataFrame) -> Dict:
    """
    Calculate statistics from the session data.
    
    Args:
        df: DataFrame containing session data
        
    Returns:
        Dictionary of statistics
    """
    if df.empty:
        return {
            'total_sessions': 0,
            'avg_score': 0,
            'max_score': 0,
            'avg_performance': 0
        }
    
    # Calculate average performance by converting string values to numbers
    def convert_to_float(value):
        if isinstance(value, str):
            # Remove percentage sign if present
            clean_value = value.replace('%', '')
            try:
                return float(clean_value)
            except:
                return 0.0
        else:
            try:
                return float(value)
            except:
                return 0.0
    
    # Extract numeric values from the Accuracy/TimeOn column
    numeric_values = df['Accuracy/TimeOn'].apply(convert_to_float)
    avg_performance = numeric_values.mean()
    
    return {
        'total_sessions': len(df),
        'avg_score': df['Score'].mean(),
        'max_score': df['Score'].max(),
        'avg_performance': avg_performance
    }

# Page configuration
st.set_page_config(
    page_title="Aim Lab Session Tracker",
    page_icon="🎯",
    layout="wide"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: 700;
        color: #FF4B4B;
        text-align: center;
        margin-bottom: 1rem;
    }
    .stat-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .stat-value {
        font-size: 2rem;
        font-weight: 700;
    }
    .stat-label {
        font-size: 0.9rem;
        opacity: 0.9;
    }
</style>
""", unsafe_allow_html=True)

# Title
st.markdown('<h1 class="main-header">Aim Lab Session Tracker</h1>', unsafe_allow_html=True)
st.markdown("---")

# Sidebar for data input
with st.sidebar:
    st.header("Data Source")
    
    data_source = st.radio(
        "Choose data input method:",
        ["Upload Files"]
    )
    
    file_paths = []
    
    if data_source == "Upload Files":
        uploaded_files = st.file_uploader(
            "Upload Aim Labs session files (JSON)",
            type=['json'],
            accept_multiple_files=True
        )
        
        if uploaded_files:
            # Save uploaded files temporarily
            temp_dir = Path("temp_sessions")
            temp_dir.mkdir(exist_ok=True)
            
            for uploaded_file in uploaded_files:
                temp_path = temp_dir / uploaded_file.name
                with open(temp_path, 'wb') as f:
                    f.write(uploaded_file.getbuffer())
                file_paths.append(str(temp_path))
    
    st.markdown("---")
    st.markdown("### About")
    st.markdown("This app analyzes your Aim Labs training sessions and provides insights into your performance.")

# Main content
if file_paths:
    # Parse files
    with st.spinner("Parsing session data..."):
        df = parse_files(file_paths)
    
    if not df.empty:

                # Filter to last day's sessions
        try:
            df = df.loc[df['Date'] >= df['Date'].max() - pd.Timedelta(days=1)]
        except:
            # If date filtering fails, take recent entries
            df = df.head(20)
        
        # Keep only the highest score for each unique task
        try:
            df = df.loc[df.groupby('Task Name')['Score'].idxmax()]
        except:
            # If grouping fails, keep the dataframe as is
            pass
        
        df = df.sort_values('Task Name')
        
        # Statistics
        stats = get_statistics(df)
        
        # Bar Chart
        st.header("Scores by Exercise")
        
        # Group by task name and get average score, sorted alphabetically
        task_scores = df.groupby('Task Name')['Score'].mean().sort_index()
        
        # Create bar chart
        fig, ax = plt.subplots(figsize=(12, 6))
        bars = ax.bar(range(len(task_scores)), task_scores.values, color='#667eea', edgecolor='#764ba2', linewidth=2)
        
        # Customize chart
        ax.set_xlabel('Exercise', fontsize=12, fontweight='bold')
        ax.set_ylabel('Average Score', fontsize=12, fontweight='bold')
        ax.set_title('Average Scores by Aim Lab Exercise', fontsize=14, fontweight='bold', pad=20)
        ax.set_xticks(range(len(task_scores)))
        ax.set_xticklabels(task_scores.index, rotation=45, ha='right')
        ax.grid(axis='y', alpha=0.3, linestyle='--')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        
        # Add value labels on bars
        for i, (bar, value) in enumerate(zip(bars, task_scores.values)):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{value:.0f}',
                   ha='center', va='bottom', fontsize=9, fontweight='bold')
        
        plt.tight_layout()
        st.pyplot(fig)
        
        st.markdown("---")
        
        # Data Table
        st.header("Session Data Table")
        
        st.info("Showing only the highest score for each unique task, sorted alphabetically by Task Name")
        
        # Display table (already sorted alphabetically)
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Task Name": st.column_config.TextColumn("Task Name", width="medium"),
                "Score": st.column_config.NumberColumn("Score", format="%.1f"),
                "Time/Accuracy": st.column_config.NumberColumn("Accuracy/TimeOn", format="%.1f"),
                "Date": st.column_config.DatetimeColumn("Date", format="DD/MM/YYYY HH:mm")
            }
        )
        
        st.markdown("---")
        
        # Export options
        st.header("Export Data")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # CSV Export
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="Download as CSV",
                data=csv,
                file_name="aimlabs_sessions.csv",
                mime="text/csv"
            )
        
        with col2:
            # Excel Export
            from io import BytesIO
            buffer = BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='Sessions')
            
            st.download_button(
                label="Download as Excel",
                data=buffer.getvalue(),
                file_name="aimlabs_sessions.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
    
    else:
        st.warning("No valid session data found in the uploaded files.")
        
else:
    # Welcome screen
    st.info("Upload session files or specify a directory to get started!")
    
    st.markdown("""
    ### How to use:
    
    1. **Upload Files**: Drag and drop your Aim Labs session files (JSON)
    2. **Or Scan Directory**: Enter the path where Aim Labs stores your session data
    3. **View Analytics**: See your performance metrics, charts, and detailed session history
    4. **Export**: Download your data as CSV or Excel
    
    ### Note:
    - Only JSON files are supported (no CSV)
    - Each JSON file should contain an array of task objects
    - Each task should have: taskName, score, performance.accTotal, and endedAt fields
    
    ### Typical Aim Labs Data Locations:
    
    - `C:\\Users\\YourName\\AppData\\Local\\Aimlabs\\klutch\\Saved\\`
    - Or your custom Aim Labs installation directory
    """)