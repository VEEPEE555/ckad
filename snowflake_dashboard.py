import streamlit as st
import snowflake.connector
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os
from typing import Optional

# Page configuration
st.set_page_config(
    page_title="Snowflake Activity Dashboard",
    page_icon="❄️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
    }
    .stMetric {
        background-color: #ffffff;
        padding: 15px;
        border-radius: 5px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)

# Title
st.title("❄️ Snowflake Activity Dashboard")

# Sidebar for connection configuration
st.sidebar.header("Snowflake Connection")

@st.cache_resource
def get_snowflake_connection():
    """Establish connection to Snowflake"""
    try:
        # Try to get credentials from Streamlit secrets first
        if hasattr(st, 'secrets') and 'snowflake' in st.secrets:
            conn = snowflake.connector.connect(
                user=st.secrets.snowflake.user,
                password=st.secrets.snowflake.password,
                account=st.secrets.snowflake.account,
                warehouse=st.secrets.snowflake.warehouse,
                database=st.secrets.snowflake.database,
                schema=st.secrets.snowflake.schema
            )
        else:
            # Fallback to sidebar inputs
            user = st.sidebar.text_input("Username", value=os.getenv("SNOWFLAKE_USER", ""))
            password = st.sidebar.text_input("Password", type="password", value=os.getenv("SNOWFLAKE_PASSWORD", ""))
            account = st.sidebar.text_input("Account", value=os.getenv("SNOWFLAKE_ACCOUNT", ""))
            warehouse = st.sidebar.text_input("Warehouse", value=os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"))
            database = st.sidebar.text_input("Database", value=os.getenv("SNOWFLAKE_DATABASE", ""))
            schema = st.sidebar.text_input("Schema", value=os.getenv("SNOWFLAKE_SCHEMA", "PUBLIC"))

            if not all([user, password, account]):
                st.sidebar.warning("Please provide all connection details")
                return None

            conn = snowflake.connector.connect(
                user=user,
                password=password,
                account=account,
                warehouse=warehouse,
                database=database,
                schema=schema
            )

        return conn
    except Exception as e:
        st.sidebar.error(f"Connection failed: {str(e)}")
        return None

def run_query(conn, query: str) -> Optional[pd.DataFrame]:
    """Execute a query and return results as DataFrame"""
    try:
        cursor = conn.cursor()
        cursor.execute(query)
        results = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        df = pd.DataFrame(results, columns=columns)
        cursor.close()
        return df
    except Exception as e:
        st.error(f"Query failed: {str(e)}")
        return None

# Connection status
conn = get_snowflake_connection()

if conn:
    st.sidebar.success("✅ Connected to Snowflake")

    # Refresh interval
    refresh_interval = st.sidebar.selectbox(
        "Auto-refresh interval (seconds)",
        options=[0, 30, 60, 300, 600],
        format_func=lambda x: "Manual" if x == 0 else f"{x}s"
    )

    # Date range selector
    st.sidebar.header("Filters")
    date_range = st.sidebar.selectbox(
        "Time Range",
        options=["Last Hour", "Last 24 Hours", "Last 7 Days", "Last 30 Days", "Custom"],
        index=1
    )

    if date_range == "Custom":
        start_date = st.sidebar.date_input("Start Date", datetime.now() - timedelta(days=7))
        end_date = st.sidebar.date_input("End Date", datetime.now())
    else:
        time_mapping = {
            "Last Hour": timedelta(hours=1),
            "Last 24 Hours": timedelta(days=1),
            "Last 7 Days": timedelta(days=7),
            "Last 30 Days": timedelta(days=30)
        }
        start_date = datetime.now() - time_mapping[date_range]
        end_date = datetime.now()

    # Main dashboard
    tabs = st.tabs(["📊 Overview", "🔍 Query History", "💾 Storage", "💰 Credits", "👥 Users"])

    # Tab 1: Overview
    with tabs[0]:
        st.header("Overview Metrics")

        # Key metrics
        col1, col2, col3, col4 = st.columns(4)

        # Query count
        query_count_sql = f"""
        SELECT COUNT(*) as QUERY_COUNT
        FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
        WHERE START_TIME >= '{start_date}'
        AND START_TIME <= '{end_date}'
        """
        query_count_df = run_query(conn, query_count_sql)

        if query_count_df is not None and not query_count_df.empty:
            with col1:
                st.metric("Total Queries", f"{query_count_df['QUERY_COUNT'].iloc[0]:,}")

        # Credits used
        credits_sql = f"""
        SELECT SUM(CREDITS_USED) as TOTAL_CREDITS
        FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
        WHERE START_TIME >= '{start_date}'
        AND START_TIME <= '{end_date}'
        """
        credits_df = run_query(conn, credits_sql)

        if credits_df is not None and not credits_df.empty:
            with col2:
                credits_value = credits_df['TOTAL_CREDITS'].iloc[0]
                st.metric("Credits Used", f"{credits_value:.2f}" if credits_value else "0.00")

        # Average query time
        avg_query_time_sql = f"""
        SELECT AVG(TOTAL_ELAPSED_TIME)/1000 as AVG_TIME_SEC
        FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
        WHERE START_TIME >= '{start_date}'
        AND START_TIME <= '{end_date}'
        """
        avg_time_df = run_query(conn, avg_query_time_sql)

        if avg_time_df is not None and not avg_time_df.empty:
            with col3:
                avg_time = avg_time_df['AVG_TIME_SEC'].iloc[0]
                st.metric("Avg Query Time", f"{avg_time:.2f}s" if avg_time else "0.00s")

        # Active users
        users_sql = f"""
        SELECT COUNT(DISTINCT USER_NAME) as ACTIVE_USERS
        FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
        WHERE START_TIME >= '{start_date}'
        AND START_TIME <= '{end_date}'
        """
        users_df = run_query(conn, users_sql)

        if users_df is not None and not users_df.empty:
            with col4:
                st.metric("Active Users", f"{users_df['ACTIVE_USERS'].iloc[0]:,}")

        # Query trends over time
        st.subheader("Query Activity Over Time")
        query_trend_sql = f"""
        SELECT
            DATE_TRUNC('hour', START_TIME) as TIME_BUCKET,
            COUNT(*) as QUERY_COUNT,
            AVG(TOTAL_ELAPSED_TIME)/1000 as AVG_DURATION_SEC
        FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
        WHERE START_TIME >= '{start_date}'
        AND START_TIME <= '{end_date}'
        GROUP BY TIME_BUCKET
        ORDER BY TIME_BUCKET
        """
        trend_df = run_query(conn, query_trend_sql)

        if trend_df is not None and not trend_df.empty:
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=trend_df['TIME_BUCKET'],
                y=trend_df['QUERY_COUNT'],
                name='Query Count',
                line=dict(color='#1f77b4', width=2)
            ))
            fig.update_layout(
                title="Queries Over Time",
                xaxis_title="Time",
                yaxis_title="Number of Queries",
                hovermode='x unified'
            )
            st.plotly_chart(fig, use_container_width=True)

        # Warehouse usage
        st.subheader("Warehouse Credit Usage")
        warehouse_sql = f"""
        SELECT
            WAREHOUSE_NAME,
            SUM(CREDITS_USED) as TOTAL_CREDITS
        FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
        WHERE START_TIME >= '{start_date}'
        AND START_TIME <= '{end_date}'
        GROUP BY WAREHOUSE_NAME
        ORDER BY TOTAL_CREDITS DESC
        LIMIT 10
        """
        warehouse_df = run_query(conn, warehouse_sql)

        if warehouse_df is not None and not warehouse_df.empty:
            fig = px.bar(
                warehouse_df,
                x='WAREHOUSE_NAME',
                y='TOTAL_CREDITS',
                title='Top 10 Warehouses by Credit Usage'
            )
            st.plotly_chart(fig, use_container_width=True)

    # Tab 2: Query History
    with tabs[1]:
        st.header("Query History")

        # Query filters
        col1, col2 = st.columns(2)
        with col1:
            query_status = st.multiselect(
                "Query Status",
                options=["SUCCESS", "FAILED", "RUNNING"],
                default=["SUCCESS", "FAILED"]
            )
        with col2:
            top_n = st.slider("Show top N queries", min_value=10, max_value=100, value=20)

        # Recent queries
        if query_status:
            status_filter = "'" + "','".join(query_status) + "'"
            queries_sql = f"""
            SELECT
                QUERY_ID,
                USER_NAME,
                WAREHOUSE_NAME,
                QUERY_TYPE,
                EXECUTION_STATUS,
                START_TIME,
                END_TIME,
                TOTAL_ELAPSED_TIME/1000 as DURATION_SEC,
                ROWS_PRODUCED,
                BYTES_SCANNED
            FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
            WHERE START_TIME >= '{start_date}'
            AND START_TIME <= '{end_date}'
            AND EXECUTION_STATUS IN ({status_filter})
            ORDER BY START_TIME DESC
            LIMIT {top_n}
            """
            queries_df = run_query(conn, queries_sql)

            if queries_df is not None and not queries_df.empty:
                st.dataframe(queries_df, use_container_width=True)

                # Query type distribution
                st.subheader("Query Type Distribution")
                query_type_sql = f"""
                SELECT
                    QUERY_TYPE,
                    COUNT(*) as COUNT
                FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
                WHERE START_TIME >= '{start_date}'
                AND START_TIME <= '{end_date}'
                GROUP BY QUERY_TYPE
                ORDER BY COUNT DESC
                """
                query_type_df = run_query(conn, query_type_sql)

                if query_type_df is not None and not query_type_df.empty:
                    fig = px.pie(
                        query_type_df,
                        values='COUNT',
                        names='QUERY_TYPE',
                        title='Query Types'
                    )
                    st.plotly_chart(fig, use_container_width=True)

    # Tab 3: Storage
    with tabs[2]:
        st.header("Storage Metrics")

        storage_sql = """
        SELECT
            TABLE_CATALOG as DATABASE_NAME,
            TABLE_SCHEMA,
            SUM(ACTIVE_BYTES)/(1024*1024*1024) as ACTIVE_GB,
            SUM(TIME_TRAVEL_BYTES)/(1024*1024*1024) as TIME_TRAVEL_GB,
            SUM(FAILSAFE_BYTES)/(1024*1024*1024) as FAILSAFE_GB
        FROM SNOWFLAKE.ACCOUNT_USAGE.TABLE_STORAGE_METRICS
        WHERE DELETED IS NULL
        GROUP BY DATABASE_NAME, TABLE_SCHEMA
        ORDER BY ACTIVE_GB DESC
        LIMIT 20
        """
        storage_df = run_query(conn, storage_sql)

        if storage_df is not None and not storage_df.empty:
            st.dataframe(storage_df, use_container_width=True)

            # Storage visualization
            fig = px.bar(
                storage_df.head(10),
                x='DATABASE_NAME',
                y=['ACTIVE_GB', 'TIME_TRAVEL_GB', 'FAILSAFE_GB'],
                title='Storage Usage by Database (Top 10)',
                barmode='stack'
            )
            st.plotly_chart(fig, use_container_width=True)

    # Tab 4: Credits
    with tabs[3]:
        st.header("Credit Consumption")

        # Credits over time
        credits_trend_sql = f"""
        SELECT
            DATE_TRUNC('day', START_TIME) as DATE,
            WAREHOUSE_NAME,
            SUM(CREDITS_USED) as CREDITS
        FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
        WHERE START_TIME >= '{start_date}'
        AND START_TIME <= '{end_date}'
        GROUP BY DATE, WAREHOUSE_NAME
        ORDER BY DATE
        """
        credits_trend_df = run_query(conn, credits_trend_sql)

        if credits_trend_df is not None and not credits_trend_df.empty:
            fig = px.line(
                credits_trend_df,
                x='DATE',
                y='CREDITS',
                color='WAREHOUSE_NAME',
                title='Credit Consumption Over Time by Warehouse'
            )
            st.plotly_chart(fig, use_container_width=True)

            # Total credits table
            st.subheader("Credit Summary by Warehouse")
            credits_summary_sql = f"""
            SELECT
                WAREHOUSE_NAME,
                SUM(CREDITS_USED) as TOTAL_CREDITS,
                AVG(CREDITS_USED) as AVG_CREDITS
            FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
            WHERE START_TIME >= '{start_date}'
            AND START_TIME <= '{end_date}'
            GROUP BY WAREHOUSE_NAME
            ORDER BY TOTAL_CREDITS DESC
            """
            credits_summary_df = run_query(conn, credits_summary_sql)

            if credits_summary_df is not None:
                st.dataframe(credits_summary_df, use_container_width=True)

    # Tab 5: Users
    with tabs[4]:
        st.header("User Activity")

        user_activity_sql = f"""
        SELECT
            USER_NAME,
            COUNT(*) as QUERY_COUNT,
            AVG(TOTAL_ELAPSED_TIME)/1000 as AVG_DURATION_SEC,
            SUM(ROWS_PRODUCED) as TOTAL_ROWS,
            MAX(START_TIME) as LAST_ACTIVITY
        FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
        WHERE START_TIME >= '{start_date}'
        AND START_TIME <= '{end_date}'
        GROUP BY USER_NAME
        ORDER BY QUERY_COUNT DESC
        LIMIT 20
        """
        user_activity_df = run_query(conn, user_activity_sql)

        if user_activity_df is not None and not user_activity_df.empty:
            st.dataframe(user_activity_df, use_container_width=True)

            # User query distribution
            fig = px.bar(
                user_activity_df.head(10),
                x='USER_NAME',
                y='QUERY_COUNT',
                title='Top 10 Users by Query Count'
            )
            st.plotly_chart(fig, use_container_width=True)

    # Auto-refresh
    if refresh_interval > 0:
        import time
        time.sleep(refresh_interval)
        st.rerun()

else:
    st.warning("⚠️ Please configure Snowflake connection in the sidebar or set up secrets.toml")

    st.info("""
    ### Setup Instructions:

    **Option 1: Using Streamlit Secrets (Recommended)**

    Create a `.streamlit/secrets.toml` file with:
    ```toml
    [snowflake]
    user = "your_username"
    password = "your_password"
    account = "your_account"
    warehouse = "your_warehouse"
    database = "your_database"
    schema = "your_schema"
    ```

    **Option 2: Using Environment Variables**

    Set these environment variables:
    - SNOWFLAKE_USER
    - SNOWFLAKE_PASSWORD
    - SNOWFLAKE_ACCOUNT
    - SNOWFLAKE_WAREHOUSE
    - SNOWFLAKE_DATABASE
    - SNOWFLAKE_SCHEMA

    **Option 3: Using Sidebar Inputs**

    Enter your credentials in the sidebar form.
    """)

# Footer
st.sidebar.markdown("---")
st.sidebar.info("Built with Streamlit & Snowflake")
