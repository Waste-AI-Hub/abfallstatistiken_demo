# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Streamlit-based interactive dashboard for waste statistics analysis in Germany. The application visualizes waste management data and demographic information at the district level (Kreise).

**Application Type:** Single-file Streamlit web application
**Main File:** `demo.py`
**Purpose:** Demonstration tool for waste forecasting and analysis with interactive maps and time-series visualizations

## Running the Application

The application uses `uv` for fast dependency management and virtual environment setup:

```bash
# Create virtual environment
uv venv

# Activate virtual environment
source .venv/bin/activate  # On macOS/Linux
# .venv\Scripts\activate   # On Windows

# Install dependencies
uv pip install streamlit geopandas matplotlib numpy pandas seaborn folium streamlit-folium gdown

# Run the application
streamlit run demo.py
```

The app will open in your default browser, typically at `http://localhost:8501`.

**Note:** Dependencies are also listed in `pyproject.toml` for reference.

## Development Tools

The project includes optional development dependencies for code quality:

```bash
# Install with dev dependencies
uv pip install -e ".[dev]"

# Format code with black (line length: 100)
black demo.py

# Lint code with ruff
ruff check demo.py

# Run tests (if any)
pytest
```

**Configuration:**
- Black: 100 character line length, targets Python 3.10+
- Ruff: Same line length, ignores E501 (line too long), enables E/F/W/I/N/UP rules

## Data Structure

The application loads all data remotely from Google Drive at runtime (no local data files needed):

1. **District Geometries and Waste Statistics** (Remote Google Drive source)
   - GeoPackage file loaded at runtime from Google Drive
   - Layer: `kreise`
   - Contains district-level geometries and waste statistics over time
   - CRS: EPSG:25832 (automatically converted to EPSG:4326 for web mapping)
   - Required columns: `1_variable_attribute_label`, `time`, `AGS` (district ID), `population`, `pop_km2`, `income_EUR`, `household_size`, and various waste type columns
   - Google Drive File ID: `1h-1pcaeuZWphvfsTGYJRWIoaD--jKVYC`

2. **Population Forecast** (Remote Google Drive source)
   - Tab-separated CSV file loaded at runtime from Google Drive
   - Tab-separated file with comma decimals (encoding: UTF-8)
   - Contains population projections by district through 2045
   - Required columns: `Raumgliederung Kennziffer`, `Raumgliederung`, `Altersgruppen`, year columns (2022-2045)
   - Note: Kennziffer has last 3 digits removed to match AGS format
   - Google Drive File ID: `1J1CRlnwutlUMSrdC-OuDftffANzQh_jZ`

**Note:** Data is cached using `@st.cache_data` decorator for performance. Files are downloaded to temporary storage during runtime.

## Architecture and Code Organization

### Single-File Structure

The entire application is contained in `demo.py` (~800 lines). Functions are organized by purpose:

**Data Loading**
- `load_data()`: Loads and transforms GeoPackage data to EPSG:4326
- `load_population_forecast()`: Loads population projections and melts year columns

**Visualization Functions**
- `create_waste_plot()`: 2×2 subplot grid showing waste types over time (household, bio, garden, recyclables)
- `create_demographic_plots()`: Complex figure with population density, income, household size distribution, and population vs waste dual-axis plot
- `create_interactive_map()`: Folium-based choropleth map with click functionality

**Display Functions**
- `display_2023_metrics()`: Shows current year metrics for the selected region

**Main Application**
- `main()`: Orchestrates page layout, session state, and component rendering

### Key Design Patterns

1. **Caching Strategy**: Uses `@st.cache_data` decorator on all data loading functions for performance
2. **Session State**: Tracks `selected_region` and `click_counter` to manage region selection across map clicks and dropdown changes
3. **Dual Selection Mechanism**: Region can be selected via dropdown selector or by clicking the map
4. **Consistent Styling**: All matplotlib plots use `seaborn-v0_8-whitegrid` style with shared color scheme and styling functions
5. **Color Scheme**: Blue-white-red diverging colormap centered on median values for choropleth maps

### Data Flow

```
Load GeoPackage → Transform CRS → Cache
                                   ↓
                    Filter by Region + Year → Generate Visualizations
                                   ↓
Load Population Forecast → Join by District ID → Add to Demographics Plot
```

## Common Development Tasks

### Modifying the Map

The interactive map in `create_interactive_map()` uses a median-centered blue-white-red color scale. To change the color scheme, modify the `cmap` definition in the function. The map automatically highlights the selected region in yellow.

### Adding New Waste Types

To add new waste type visualizations in `create_waste_plot()`:
1. Add the column name to the `columns` list (currently: household_waste, bio_waste, garden_waste, recyclables)
2. Add corresponding label to `labels` list
3. Add color to `colors` list
4. Update subplot grid dimensions if needed (currently 2×2)

### Modifying Metrics Display

The metrics display in `main()` shows 6 key indicators. To add/remove metrics, adjust the `st.columns()` count and add corresponding `with colN:` blocks.

### Handling Missing Data

The application uses extensive `pd.notna()` checks and displays "Keine Daten" for missing values. Error handling uses try-except blocks with `st.warning()` for non-critical failures.

## Important Technical Details

### Coordinate System Transformations
The GeoPackage uses EPSG:25832 (UTM Zone 32N) but must be transformed to EPSG:4326 (WGS84) for Folium web mapping. This transformation happens in `load_data()` via `.to_crs('EPSG:4326')`.

### Population Forecast Integration
The population forecast uses 3-digit district codes (Kennziffer with last 3 characters removed in `load_population_forecast()`). Forecast data is joined with historical data using the AGS (district ID) and displayed with dashed lines on demographic plots.

### Matplotlib Figure Management
All plotting functions return `fig` objects which are displayed using `st.pyplot(fig)`. No `plt.show()` calls are needed in Streamlit.

## Known Issues and Gotchas

1. **Session State Sync**: The `click_counter` mechanism ensures dropdown and map clicks stay synchronized - this is intentional behavior, not an issue

## Styling Conventions

The application uses a consistent visual design:
- **Primary color**: `#2E86AB` (blue)
- **Background**: `#FAFAFA` (light gray)
- **Grid color**: `#E5E9F0` with 0.3 alpha
- **Markers**: White fill with colored edge (width=2)
- **Line width**: 3px for main lines, 2px for averages
- **Legend**: White background, gray border, no shadow
- **Font colors**: `#2E3440` for titles, `#4C566A` for labels

All charts follow this styling to maintain visual consistency across the dashboard.
