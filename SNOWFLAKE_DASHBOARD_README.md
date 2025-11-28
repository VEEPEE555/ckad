# ❄️ Snowflake Activity Dashboard

A comprehensive Streamlit dashboard for monitoring and analyzing Snowflake activity, including query history, credit consumption, storage metrics, and user activity.

## Features

### 📊 Overview Tab
- **Key Metrics**: Total queries, credits used, average query time, active users
- **Query Activity Trends**: Visualize query patterns over time
- **Warehouse Credit Usage**: See which warehouses consume the most credits

### 🔍 Query History Tab
- Recent query execution history with detailed metrics
- Filter by query status (SUCCESS, FAILED, RUNNING)
- Query type distribution analysis
- Query performance metrics (duration, rows produced, bytes scanned)

### 💾 Storage Tab
- Database and schema storage metrics
- Active storage, Time Travel, and Failsafe bytes tracking
- Visual breakdown of storage consumption by database

### 💰 Credits Tab
- Credit consumption trends over time
- Warehouse-level credit analysis
- Average and total credit usage metrics

### 👥 Users Tab
- User activity tracking
- Query count by user
- Last activity timestamps
- Top users by query volume

## Prerequisites

- Python 3.8 or higher
- Snowflake account with access to `ACCOUNT_USAGE` schema
- Appropriate privileges to query `SNOWFLAKE.ACCOUNT_USAGE` views

## Installation

1. **Clone the repository** (or navigate to the project directory):
   ```bash
   cd /path/to/ckad
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

You have three options to configure Snowflake credentials:

### Option 1: Streamlit Secrets (Recommended for Production)

1. Create a `.streamlit` directory:
   ```bash
   mkdir -p .streamlit
   ```

2. Create `.streamlit/secrets.toml`:
   ```bash
   cp secrets.toml.example .streamlit/secrets.toml
   ```

3. Edit `.streamlit/secrets.toml` with your credentials:
   ```toml
   [snowflake]
   user = "your_username"
   password = "your_password"
   account = "your_account_identifier"
   warehouse = "COMPUTE_WH"
   database = "SNOWFLAKE"
   schema = "ACCOUNT_USAGE"
   ```

### Option 2: Environment Variables

1. Copy the example file:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` with your credentials:
   ```bash
   SNOWFLAKE_USER=your_username
   SNOWFLAKE_PASSWORD=your_password
   SNOWFLAKE_ACCOUNT=your_account_identifier
   SNOWFLAKE_WAREHOUSE=COMPUTE_WH
   SNOWFLAKE_DATABASE=SNOWFLAKE
   SNOWFLAKE_SCHEMA=ACCOUNT_USAGE
   ```

3. Load environment variables before running:
   ```bash
   source .env  # Linux/Mac
   # or
   set -a; source .env; set +a  # Linux/Mac (alternative)
   ```

### Option 3: Sidebar Inputs (Quick Testing)

Simply run the app and enter your credentials in the sidebar form.

## Running the Dashboard

Start the Streamlit app:

```bash
streamlit run snowflake_dashboard.py
```

The dashboard will open in your default web browser at `http://localhost:8501`

## Required Snowflake Privileges

Your Snowflake user needs access to the following views in `SNOWFLAKE.ACCOUNT_USAGE`:

- `QUERY_HISTORY`
- `WAREHOUSE_METERING_HISTORY`
- `TABLE_STORAGE_METRICS`

Grant privileges (run as ACCOUNTADMIN):

```sql
GRANT IMPORTED PRIVILEGES ON DATABASE SNOWFLAKE TO ROLE YOUR_ROLE;
```

Or grant specific view access:

```sql
GRANT SELECT ON VIEW SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY TO ROLE YOUR_ROLE;
GRANT SELECT ON VIEW SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY TO ROLE YOUR_ROLE;
GRANT SELECT ON VIEW SNOWFLAKE.ACCOUNT_USAGE.TABLE_STORAGE_METRICS TO ROLE YOUR_ROLE;
```

## Usage Tips

1. **Time Range Selection**: Use the sidebar to filter data by different time ranges (Last Hour, Last 24 Hours, Last 7 Days, Last 30 Days, or Custom)

2. **Auto-Refresh**: Enable auto-refresh to keep the dashboard updated automatically

3. **Query Filters**: In the Query History tab, filter by query status to focus on specific types of queries

4. **Export Data**: All tables in the dashboard can be expanded to full screen and data can be downloaded

## Dashboard Features Details

### Metrics Cards
- Real-time KPIs displayed at the top of the Overview tab
- Automatically update based on selected time range

### Interactive Charts
- All charts are built with Plotly for interactive exploration
- Hover over data points for detailed information
- Zoom, pan, and download chart images

### Data Tables
- Sortable columns
- Full-screen view available
- Export to CSV functionality

## Troubleshooting

### Connection Issues

**Problem**: "Connection failed: 250001: Could not connect to Snowflake backend"
- **Solution**: Verify your account identifier format (e.g., `xy12345.us-east-1`)

**Problem**: "Object does not exist, or operation cannot be performed"
- **Solution**: Ensure your role has access to `SNOWFLAKE.ACCOUNT_USAGE` schema

### Data Issues

**Problem**: "No data available"
- **Solution**: `ACCOUNT_USAGE` views have latency (up to 45 minutes). Check with a longer time range.

**Problem**: Slow query performance
- **Solution**: Reduce the time range or limit the number of results

### Authentication

**Problem**: "Invalid username or password"
- **Solution**: Verify credentials and check if MFA is enabled (may require different authentication method)

## Security Best Practices

1. **Never commit credentials** to version control
   - Add `.streamlit/secrets.toml` and `.env` to `.gitignore`

2. **Use role-based access control** in Snowflake
   - Create a dedicated read-only role for the dashboard

3. **Rotate passwords regularly**
   - Update credentials in your secrets file periodically

4. **Use network policies** in Snowflake
   - Restrict access to specific IP addresses if possible

## Customization

### Adding New Queries

Add custom queries in the appropriate tab section:

```python
custom_sql = """
SELECT your_custom_query
FROM SNOWFLAKE.ACCOUNT_USAGE.YOUR_VIEW
WHERE your_conditions
"""
custom_df = run_query(conn, custom_sql)
```

### Modifying Time Ranges

Edit the `time_mapping` dictionary in `snowflake_dashboard.py`:

```python
time_mapping = {
    "Last Hour": timedelta(hours=1),
    "Last 6 Hours": timedelta(hours=6),  # Add new option
    # ... existing options
}
```

### Styling

Modify the custom CSS in the `st.markdown()` section at the top of the file.

## Performance Considerations

- `ACCOUNT_USAGE` views have latency (typically 45 minutes to 3 hours)
- For real-time monitoring, consider using `INFORMATION_SCHEMA` views instead
- Large time ranges may result in slower query performance
- Consider adding query result caching for frequently accessed data

## Data Retention

Snowflake `ACCOUNT_USAGE` data retention:
- Query History: 1 year
- Warehouse Metering: 1 year
- Storage Metrics: 1 year

## Support & Contribution

For issues or questions:
1. Check the troubleshooting section above
2. Review Snowflake documentation on ACCOUNT_USAGE views
3. Open an issue in the repository

## License

This dashboard is provided as-is for monitoring Snowflake activity.

## Version History

- **v1.0.0** (2025-11-28): Initial release
  - Query history monitoring
  - Credit consumption tracking
  - Storage analytics
  - User activity analysis
  - Multi-tab dashboard interface
