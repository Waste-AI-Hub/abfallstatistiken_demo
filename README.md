# Abfallstatistiken Demo

Interactive dashboard for waste statistics analysis in Germany.

## Setup

```bash
# Create virtual environment
uv venv

# Activate virtual environment
source .venv/bin/activate  # On macOS/Linux
# .venv\Scripts\activate   # On Windows

# Install dependencies
uv pip install streamlit geopandas matplotlib numpy pandas seaborn folium streamlit-folium gdown
```

## Running the Application

```bash
# Activate virtual environment
source .venv/bin/activate

# Run the Streamlit app
streamlit run demo.py
```

## Data Sources

All data is loaded remotely from Google Drive at runtime (no local data files needed):

- **District geometries and waste statistics** - GeoPackage loaded from Google Drive
- **Population forecast** - CSV file loaded from Google Drive

Data is cached after the first load for optimal performance.

## Features

- Interactive map of German districts with waste statistics
- Time-series visualization of waste types (household, bio, garden, recyclables)
- Demographic analysis (population density, income, household size)
- Population forecast integration through 2045
- Click-to-select regions on map with synchronized dropdown

## Development

Optional development tools are available:

```bash
# Install with dev dependencies
uv pip install -e ".[dev]"

# Format code with black
black demo.py

# Lint code with ruff
ruff check demo.py
```

## Technical Details

- **CRS Transformation**: Data is automatically transformed from EPSG:25832 to EPSG:4326 for web mapping
- **Caching**: Uses Streamlit's `@st.cache_data` decorator for performance
- **Session State**: Manages region selection across UI interactions
