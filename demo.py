import streamlit as st
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import matplotlib.colors as mcolors
import folium
from streamlit_folium import st_folium
import tempfile
import os
import gdown

# Set page config
st.set_page_config(
    page_title="Demo Abfallprognose",
    page_icon="♻️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #2E86AB;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-container {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .legend-text {
        font-size: 0.9rem;
        color: #666;
        margin-top: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# Cache data loading
@st.cache_data
def load_data():
    """Load and preprocess the data from Google Drive"""
    try:
        # Download GeoPackage from Google Drive using gdown
        file_id = "1h-1pcaeuZWphvfsTGYJRWIoaD--jKVYC"
        url = f"https://drive.google.com/uc?id={file_id}"

        # Create a temporary file to store the downloaded GeoPackage
        with tempfile.NamedTemporaryFile(delete=False, suffix='.gpkg') as tmp_file:
            tmp_file_path = tmp_file.name

        # Download the file using gdown (handles large files and virus scan warnings)
        gdown.download(url, tmp_file_path, quiet=False, fuzzy=True)

        # Read the GeoPackage from the temporary file
        kreise = gpd.read_file(tmp_file_path, layer="kreise")

        # Clean up temporary file
        os.unlink(tmp_file_path)

        # Transform CRS from EPSG:25832 to EPSG:4326 for web mapping
        if kreise.crs != 'EPSG:4326':
            kreise = kreise.to_crs('EPSG:4326')
        return kreise
    except Exception as e:
        st.error(f"Fehler beim Laden der Kreise-Daten von Google Drive: {e}")
        return gpd.GeoDataFrame()

@st.cache_data
def load_population_forecast():
    """Load population forecast data from Google Drive"""

    try:
        # Load directly from Google Drive
        google_drive_url = "https://drive.google.com/uc?export=download&id=1J1CRlnwutlUMSrdC-OuDftffANzQh_jZ"
        forecast_df = pd.read_csv(google_drive_url,
                                    sep='\t', decimal=',', encoding="utf-8")

        # Remove last two zeros from Kennziffer to match other datasets
        forecast_df['Raumgliederung Kennziffer'] = forecast_df['Raumgliederung Kennziffer'].astype(str).str[:-3].astype(int)

        # Filter for "Gesamt" age group only
        forecast_df = forecast_df[forecast_df['Altersgruppen'] == 'Gesamt'].copy()

        # Melt the dataframe to have year columns as rows
        forecast_melted = forecast_df.melt(
            id_vars=['Raumgliederung Kennziffer', 'Raumgliederung'],
            value_vars=['2022', '2025', '2030', '2035', '2040', '2045'],
            var_name='year',
            value_name='population_change_pct'
        )

        # Convert year to int
        forecast_melted['year'] = forecast_melted['year'].astype(int)
        return forecast_melted
    except Exception as e:
        st.warning(f"Fehler beim Laden der Bevölkerungsprognose von Google Drive: {e}")
        return pd.DataFrame()

def create_waste_plot(kreise, region_name):
    """Create waste types over time plots as four separate subplots"""
    columns = ["household_waste_kg_per_capita", "bio_waste_kg_per_capita", 
               "garden_waste_kg_per_capita", "recyclables_kg_per_capita"]
    labels = ["Haus- und Sperrmüll", "Biomüll", "Gartenschnitt", "Wertstoffe"]
    colors = ["#1f77b4", "#2ca02c", "#ff7f0e", "#9467bd"]
    
    # Create 2x2 subplot layout (more dense with less spacing)
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    axes = axes.flatten()  # Flatten for easier indexing
    
    # Set overall style
    plt.style.use('seaborn-v0_8-whitegrid')
    fig.patch.set_facecolor('white')
    
    # Find global min and max values across all waste types to set uniform scale
    all_values = []
    region_data = kreise[kreise["1_variable_attribute_label"] == region_name].sort_values("time")
    
    for col in columns:
        # Get regional values
        if not region_data.empty:
            all_values.extend(region_data[col].dropna().tolist())
        
        # Get Germany average values
        avg_data = kreise.groupby("time")[col].mean()
        all_values.extend(avg_data.dropna().tolist())
    
    # Calculate global y-axis limits with some padding
    global_min = min(all_values) * 0.95  # 5% padding below
    global_max = max(all_values) * 1.05  # 5% padding above
    
    # Plot each waste type in its own subplot
    for i, (col, label, color) in enumerate(zip(columns, labels, colors)):
        ax = axes[i]
        
        # Plot for selected region
        if not region_data.empty:
            ax.plot(region_data["time"], region_data[col], 
                   marker="o", color=color, linewidth=3, markersize=8,
                   label=region_name, alpha=0.9, markerfacecolor='white',
                   markeredgewidth=2, markeredgecolor=color)
        
        # Plot for Germany average
        avg_data = kreise.groupby("time")[col].mean().sort_index()
        ax.plot(avg_data.index, avg_data.values, 
               linestyle="--", alpha=0.7, color=color, linewidth=2,
               label="Deutschland Ø")
        
        # Set uniform y-axis limits for all subplots
        ax.set_ylim(global_min, global_max)
        
        # Styling for each subplot
        ax.set_title(label, fontsize=16, fontweight='bold', pad=20, color='#2E3440')
        ax.set_xlabel("Jahr", fontsize=12, color='#4C566A')
        ax.set_ylabel("kg pro Einwohner", fontsize=12, color='#4C566A')
        
        # Grid and background styling
        ax.grid(True, alpha=0.3, linestyle='-', linewidth=0.8)
        ax.set_facecolor('#FAFAFA')
        
        # Spine styling
        for spine in ax.spines.values():
            spine.set_color('#E5E9F0')
            spine.set_linewidth(1)
        
        # Legend styling - simplified to match map legend
        legend = ax.legend(loc='upper left', frameon=True, fancybox=False, 
                          shadow=False, fontsize=10)
        legend.get_frame().set_facecolor('white')
        legend.get_frame().set_alpha(1.0)
        legend.get_frame().set_edgecolor('#cccccc')
        legend.get_frame().set_linewidth(1)
        
        # Tick styling
        ax.tick_params(axis='both', which='major', labelsize=10, 
                      colors='#4C566A', length=4)
        
        # Add subtle background gradient effect
        ax.axhspan(global_min, global_max, alpha=0.1, 
                  color=color, zorder=0)
    
    # Adjust layout with tighter spacing
    plt.tight_layout(rect=[0, 0.02, 1, 0.98])
    #plt.subplots_adjust(hspace=0.15, wspace=0.2)  # Reduced spacing between subplots
    
    return fig

def create_demographic_plots(kreise, region_name):
    """Create population density, income, household size, and population vs waste plots"""
    # Create 2x2 subplot layout - demographic plots on top, population vs waste on bottom
    fig = plt.figure(figsize=(18, 12))
    
    # Set overall style to match waste plots
    plt.style.use('seaborn-v0_8-whitegrid')
    fig.patch.set_facecolor('white')
    
    # Colors for the variables
    color_density = "#9467bd"  # Purple
    color_income = "#8c564b"   # Brown
    color_household = "#d62728"  # Red
    
    region_data = kreise[kreise["1_variable_attribute_label"] == region_name].sort_values("time")
    region_id = region_data.reset_index()["AGS"][0]

    # Load population forecast data
    forecast_data = load_population_forecast()
    
    # Top row: 3 demographic plots
    # 1. Population density over time
    ax1 = plt.subplot(2, 2, 1)
    if not region_data.empty:
        ax1.plot(region_data["time"], region_data["pop_km2"], 
                marker="o", color=color_density, linewidth=3, markersize=8,
                label=region_name, alpha=0.9, markerfacecolor='white',
                markeredgewidth=2, markeredgecolor=color_density)
    
    avg_density = kreise.groupby("time")["pop_km2"].mean().sort_index()
    ax1.plot(avg_density.index, avg_density.values, linestyle="--", 
            color=color_density, alpha=0.7, linewidth=2,
            label="Deutschland Ø")
    
    # Styling to match waste plots
    ax1.set_title("Bevölkerungsdichte", fontsize=16, fontweight='bold', pad=20, color='#2E3440')
    ax1.set_xlabel("Jahr", fontsize=12, color='#4C566A')
    ax1.set_ylabel("Einwohner pro km²", fontsize=12, color='#4C566A')
    ax1.grid(True, alpha=0.3, linestyle='-', linewidth=0.8)
    ax1.set_facecolor('#FAFAFA')
    
    for spine in ax1.spines.values():
        spine.set_color('#E5E9F0')
        spine.set_linewidth(1)
    
    legend = ax1.legend(loc='upper left', frameon=True, fancybox=False, 
                      shadow=False, fontsize=10)
    legend.get_frame().set_facecolor('white')
    legend.get_frame().set_alpha(1.0)
    legend.get_frame().set_edgecolor('#cccccc')
    legend.get_frame().set_linewidth(1)
    
    ax1.tick_params(axis='both', which='major', labelsize=10, 
                  colors='#4C566A', length=4)
    ax1.axhspan(ax1.get_ylim()[0], ax1.get_ylim()[1], alpha=0.1, 
              color=color_density, zorder=0)
    
    # 2. Income over time
    ax2 = plt.subplot(2, 2, 2)
    if not region_data.empty:
        ax2.plot(region_data["time"], region_data["income_EUR"], 
                marker="o", color=color_income, linewidth=3, markersize=8,
                label=region_name, alpha=0.9, markerfacecolor='white',
                markeredgewidth=2, markeredgecolor=color_income)
    
    avg_income = kreise.groupby("time")["income_EUR"].mean().sort_index()
    ax2.plot(avg_income.index, avg_income.values, linestyle="--", 
            color=color_income, alpha=0.7, linewidth=2,
            label="Deutschland Ø")
    
    # Styling to match waste plots
    ax2.set_title("Einkommen", fontsize=16, fontweight='bold', pad=20, color='#2E3440')
    ax2.set_xlabel("Jahr", fontsize=12, color='#4C566A')
    ax2.set_ylabel("EUR pro Einwohner", fontsize=12, color='#4C566A')
    ax2.grid(True, alpha=0.3, linestyle='-', linewidth=0.8)
    ax2.set_facecolor('#FAFAFA')
    
    for spine in ax2.spines.values():
        spine.set_color('#E5E9F0')
        spine.set_linewidth(1)
    
    legend = ax2.legend(loc='upper left', frameon=True, fancybox=False, 
                      shadow=False, fontsize=10)
    legend.get_frame().set_facecolor('white')
    legend.get_frame().set_alpha(1.0)
    legend.get_frame().set_edgecolor('#cccccc')
    legend.get_frame().set_linewidth(1)
    
    ax2.tick_params(axis='both', which='major', labelsize=10, 
                  colors='#4C566A', length=4)
    ax2.axhspan(ax2.get_ylim()[0], ax2.get_ylim()[1], alpha=0.1, 
              color=color_income, zorder=0)
    
    # 3. Household size distribution (latest year)
    ax3 = plt.subplot(2, 2, 3)
    latest_year = kreise['time'].max()
    latest_data = kreise[kreise['time'] == latest_year]
    
    # Create histogram of household sizes
    household_sizes = latest_data['household_size'].dropna()
    n_bins = 30
    
    # Plot histogram
    n, bins, patches = ax3.hist(household_sizes, bins=n_bins, alpha=0.7, 
                              color=color_household, edgecolor='black', linewidth=0.5)
    
    # Highlight selected region's position
    if not region_data.empty:
        region_household_size = region_data[region_data['time'] == latest_year]['household_size'].iloc[0] if len(region_data[region_data['time'] == latest_year]) > 0 else None
        if pd.notna(region_household_size):
            ax3.axvline(region_household_size, color='yellow', linewidth=4, 
                      label=f'{region_name}: {region_household_size:.2f}', alpha=0.9)
    
    # Add Germany average line
    germany_avg_household = household_sizes.mean()
    ax3.axvline(germany_avg_household, color=color_household, linewidth=3, 
              linestyle='--', alpha=0.8, label=f'Deutschland Ø: {germany_avg_household:.2f}')
    
    # Styling to match waste plots
    ax3.set_title("Haushaltsgröße Verteilung (Zensus 2011)", fontsize=16, fontweight='bold', pad=20, color='#2E3440')
    ax3.set_xlabel("Personen pro Haushalt", fontsize=12, color='#4C566A')
    ax3.set_ylabel("Anzahl Kreise", fontsize=12, color='#4C566A')
    ax3.grid(True, alpha=0.3, linestyle='-', linewidth=0.8)
    ax3.set_facecolor('#FAFAFA')
    
    for spine in ax3.spines.values():
        spine.set_color('#E5E9F0')
        spine.set_linewidth(1)
    
    legend = ax3.legend(loc='upper right', frameon=True, fancybox=False, 
                      shadow=False, fontsize=10)
    legend.get_frame().set_facecolor('white')
    legend.get_frame().set_alpha(1.0)
    legend.get_frame().set_edgecolor('#cccccc')
    legend.get_frame().set_linewidth(1)
    
    ax3.tick_params(axis='both', which='major', labelsize=10, 
                  colors='#4C566A', length=4)
    ax3.axhspan(ax3.get_ylim()[0], ax3.get_ylim()[1], alpha=0.1, 
              color=color_household, zorder=0)
    
    # 4. Population vs Household waste (bottom right) - with fixed y-axis scaling and population forecast
    ax4 = plt.subplot(2, 2, 4)
    
    # First y-axis: Population
    color1 = '#2E86AB'
    ax4.set_xlabel('Jahr', fontsize=12, color='#4C566A')
    ax4.set_ylabel('Bevölkerung', color=color1, fontsize=12)
    
    if not region_data.empty and 'population' in region_data.columns:
        ax4.plot(region_data["time"], region_data["population"], 
                color=color1, marker='o', linewidth=3, markersize=8,
                label='Bevölkerung (historisch)', alpha=0.9, markerfacecolor='white',
                markeredgewidth=2, markeredgecolor=color1)
        
        # Add population forecast if available
        if not forecast_data.empty:
            # Find the region in forecast data (need to match by region name or ID)
            # Try to match by region name first (removing potential prefixes/suffixes)
            region_forecast = forecast_data[forecast_data['Raumgliederung Kennziffer'] == int(region_id)]
            
            if region_forecast is not None and not region_forecast.empty:
                # Get the 2022 population as baseline
                baseline_pop = region_data[region_data["time"] == 2022]["population"]
                if not baseline_pop.empty:
                    baseline_pop = baseline_pop.iloc[0]
                    
                    # Calculate absolute population values from percentage changes
                    forecast_years = region_forecast['year'].values
                    forecast_changes = region_forecast['population_change_pct'].values
                    forecast_populations = baseline_pop * (1 + forecast_changes / 100)
                    
                    # Plot forecast line (dashed)
                    ax4.plot(forecast_years, forecast_populations, 
                            color=color1, marker='s', linewidth=2, markersize=6,
                            linestyle='--', alpha=0.7, markerfacecolor='white',
                            markeredgewidth=1, markeredgecolor=color1,
                            label='Bevölkerung (Prognose)')
        
        # Set y-axis limits for population with minimum at least 2/3 of average
        all_pop_values = region_data["population"].dropna().tolist()
        
        # Add forecast values to scaling if available
        if not forecast_data.empty and region_forecast is not None and not region_forecast.empty:
            baseline_pop = region_data[region_data["time"] == 2023]["population"]
            if not baseline_pop.empty:
                baseline_pop = baseline_pop.iloc[0]
                forecast_changes = region_forecast['population_change_pct'].values
                forecast_populations = baseline_pop * (1 + forecast_changes / 100)
                all_pop_values.extend(forecast_populations.tolist())
        
        if all_pop_values:
            pop_avg = np.mean(all_pop_values)
            pop_min = min(all_pop_values)
            pop_max = max(all_pop_values)
            
            # Set minimum to at least 2/3 of average
            y_min = min(pop_min, pop_avg * 2/3)
            y_max = max(pop_max, pop_avg * 1.1)  # Add some padding at the top
            ax4.set_ylim(y_min, y_max)
    
    ax4.tick_params(axis='y', labelcolor=color1)
    ax4.grid(True, alpha=0.3, linestyle='-', linewidth=0.8)
    ax4.set_facecolor('#FAFAFA')
    
    # Second y-axis: Household waste total
    ax4_twin = ax4.twinx()
    color2 = '#D62728'
    ax4_twin.set_ylabel('Abfallmenge (Tonnen)', color=color2, fontsize=12)
    
    # Collect all waste data for y-axis scaling
    waste_values = []
    
    if not region_data.empty and 'household_waste' in region_data.columns:
        waste_data = region_data["household_waste"].dropna()
        waste_values.extend(waste_data.tolist())
        
        ax4_twin.plot(region_data["time"], region_data["household_waste"],
                     color=color2, marker='s', linewidth=3, markersize=8,
                     label='Hausmüll Gesamtmenge', alpha=0.9, markerfacecolor='white',
                     markeredgewidth=2, markeredgecolor=color2)

    # Set y-axis limits for waste data with minimum at least 2/3 of average
    if waste_values:
        waste_avg = np.mean(waste_values)
        waste_min = min(waste_values)
        waste_max = max(waste_values)
        
        # Set minimum to at least 2/3 of average
        y_min_waste = min(waste_min, waste_avg * 2/3)
        y_max_waste = max(waste_max, waste_avg * 1.1)  # Add some padding at the top
        ax4_twin.set_ylim(y_min_waste, y_max_waste)
    
    ax4_twin.tick_params(axis='y', labelcolor=color2)
    
    # Styling to match other plots
    ax4.set_title('Bevölkerung und Abfallmengen', fontsize=16, fontweight='bold', pad=20, color='#2E3440')
    
    # Spine styling
    for spine in ax4.spines.values():
        spine.set_color('#E5E9F0')
        spine.set_linewidth(1)
    
    # Combined legend
    lines1, labels1 = ax4.get_legend_handles_labels()
    lines2, labels2 = ax4_twin.get_legend_handles_labels()
    if lines1 or lines2:
        legend = ax4.legend(lines1 + lines2, labels1 + labels2, 
                           loc='upper left', frameon=True, fancybox=False, 
                           shadow=False, fontsize=10)
        legend.get_frame().set_facecolor('white')
        legend.get_frame().set_alpha(1.0)
        legend.get_frame().set_edgecolor('#cccccc')
        legend.get_frame().set_linewidth(1)
    
    # Tick styling
    ax4.tick_params(axis='both', which='major', labelsize=10, 
                   colors='#4C566A', length=4)
    ax4_twin.tick_params(axis='both', which='major', labelsize=10, 
                        colors='#4C566A', length=4)
    
    # Adjust layout with tighter spacing
    plt.tight_layout(rect=[0, 0.02, 1, 0.98])
    plt.subplots_adjust(hspace=0.3, wspace=0.3)
    
    return fig

def create_interactive_map(kreise, var, year, selected_region=None):
    """Create interactive Folium map showing regions with click functionality"""
    # Filter data for the specific year
    year_data = kreise[kreise["time"] == year].copy()
    
    # Filter out rows with missing geometries
    year_data = year_data[year_data.geometry.notna()].copy()
    year_data = year_data[~year_data.geometry.is_empty].copy()
    
    if year_data.empty:
        st.error("Keine gültigen Geometriedaten für das ausgewählte Jahr gefunden.")
        return None
    
    # Ensure CRS is WGS84 for Folium
    if year_data.crs != 'EPSG:4326':
        year_data = year_data.to_crs('EPSG:4326')
    
    # Calculate median for color coding
    median_value = year_data[var].median()
    min_val = year_data[var].min()
    max_val = year_data[var].max()
    
    # Create base map centered on Germany
    m = folium.Map(
        location=[51.1657, 10.4515],  # Germany center
        zoom_start=6,
        tiles="OpenStreetMap"
    )
    
    # Create a simple choropleth without the separate GeoJson layer
    # Add each region individually with click functionality
    for idx, row in year_data.iterrows():
        # Skip if geometry is invalid
        if row.geometry is None or row.geometry.is_empty:
            continue
            
        # Color based on median-centered scale (blue-white-red)
        # Use two-slope normalization with median as center
        if row[var] <= median_value:
            # Below or at median: scale from 0 to 0.5 (blue to white)
            if median_value > min_val:
                norm_val = 0.5 * (row[var] - min_val) / (median_value - min_val)
            else:
                norm_val = 0.5
        else:
            # Above median: scale from 0.5 to 1.0 (white to red)
            if max_val > median_value:
                norm_val = 0.5 + 0.5 * (row[var] - median_value) / (max_val - median_value)
            else:
                norm_val = 0.5

        # Use matplotlib colormap for blue-white-red
        cmap = mcolors.LinearSegmentedColormap.from_list("blue_red", ["#4444ff", "#ffffff", "#ff4444"])
        rgba = cmap(norm_val)
        fill_color = mcolors.to_hex(rgba)
            
        # Highlight selected region
        if selected_region and row["1_variable_attribute_label"] == selected_region:
            fill_color = "#ffff00"  # Yellow for selected
            weight = 4
            fill_opacity = 0.8
        else:
            weight = 1
            fill_opacity = 0.6
        
        # Create GeoJson with click functionality
        region_name = row['1_variable_attribute_label']
        geojson = folium.GeoJson(
            row.geometry,
            style_function=lambda feature, fill_color=fill_color, weight=weight, fill_opacity=fill_opacity: {
                "fillColor": fill_color,
                "color": "black",
                "weight": weight,
                "fillOpacity": fill_opacity,
                "opacity": 1,
            },
            tooltip=folium.Tooltip(
                f"<b>{region_name}</b><br>"
                f"Haus- und Sperrmüll: {row[var]:.1f} kg/Einwohner<br>",
                sticky=True,
                style="font-size: 12px; padding: 10px;"
            )
        )
        
        geojson.add_to(m)
    
    # Add continuous colorbar legend (smaller and aligned with map border)
    legend_html = f"""
    <div style="position: fixed; 
                bottom: 10px; left: 10px; width: 180px; height: 100px; 
                background-color: white; border:1px solid grey; z-index:9999; 
                font-size:10px; padding: 8px; border-radius: 3px;
                box-shadow: 0 0 5px rgba(0,0,0,0.3);">
    <p style="margin: 0 0 5px 0;"><strong>Haus- und Sperrmüll {year}</strong></p>
    
    <!-- Continuous colorbar -->
    <div style="display: flex; align-items: center; margin: 3px 0;">
        <div style="width: 100px; height: 12px; 
                    background: linear-gradient(to right, #4444ff, #ffffff, #ff4444);
                    border: 1px solid black; margin-right: 8px;"></div>
        <div style="font-size: 8px; line-height: 1;">
            <div>{min_val:.1f}</div>
            <div>{max_val:.1f}</div>
        </div>
    </div>
    
    <p style="font-size: 9px; margin: 3px 0; line-height: 1.2;">
        <span style="color:#4444ff;">■</span> Niedrig 
        <span style="color:#ff4444;">■</span> Hoch
    </p>
    <p style="font-size: 9px; margin: 2px 0;">
        Median: {median_value:.1f} kg/EW
    </p>
    <p style="font-size: 8px; margin: 2px 0;">
        <span style="color:#ffff00;">■</span> Ausgewählt
    </p>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))
    
    return m

def display_2023_metrics(kreise, region_name):
    """Display key 2023 metrics for the selected region"""
    region_data = kreise[kreise["1_variable_attribute_label"] == region_name]
    data_2023 = region_data[region_data["time"] == 2023]
    avg_income_2022 = region_data[region_data["time"] == 2022]
    if len(avg_income_2022) > 0:
        avg_income_2022 = avg_income_2022.iloc[0]

    if data_2023.empty:
        st.warning("Keine Daten verfügbar")
        return
    
    row = data_2023.iloc[0]
    
    # Create metrics columns - now 6 columns to include income and household size
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    
    with col1:
        if 'population' in row and pd.notna(row['population']):
            st.metric(
                label="👥 Bevölkerung 2023",
                value=f"{row['population']:,.0f}".replace(",", "."),
                help="Gesamtbevölkerung der Region"
            )
        else:
            st.metric(
                label="👥 Bevölkerung 2023",
                value="Keine Daten",
                help="Gesamtbevölkerung der Region"
            )
    
    with col2:
        if 'household_waste' in row and pd.notna(row['household_waste']):
            st.metric(
                label="🗑️ Hausmüll Total 2023",
                value=f"{row['household_waste']:,.0f} t".replace(",", "."),
                help="Gesamtmenge Haus- und Sperrmüll in Tonnen"
            )
        else:
            st.metric(
                label="🗑️ Hausmüll Total 2023",
                value="Keine Daten",
                help="Gesamtmenge Haus- und Sperrmüll in Tonnen"
            )
    
    with col3:
        if 'household_waste_kg_per_capita' in row and pd.notna(row['household_waste_kg_per_capita']):
            st.metric(
                label="📊 Hausmüll pro Kopf 2023",
                value=f"{row['household_waste_kg_per_capita']:.0f} kg",
                help="Haus- und Sperrmüll pro Einwohner"
            )
        else:
            st.metric(
                label="📊 Hausmüll pro Kopf 2023",
                value="Keine Daten",
                help="Haus- und Sperrmüll pro Einwohner"
            )
    
    with col4:
        if 'pop_km2' in row and pd.notna(row['pop_km2']):
            st.metric(
                label="🏘️ Bevölkerungsdichte 2023",
                value=f"{row['pop_km2']:.0f} EW/km²",
                help="Einwohner pro Quadratkilometer"
            )
        else:
            st.metric(
                label="🏘️ Bevölkerungsdichte 2023",
                value="Keine Daten",
                help="Einwohner pro Quadratkilometer"
            )
    
    with col5:
        if 'income_EUR' in avg_income_2022 and pd.notna(avg_income_2022['income_EUR']):
            st.metric(
                label="💰 Einkommen 2022",
                value=f"{avg_income_2022['income_EUR']:,.0f} €".replace(",", "."),
                help="Durchschnittliches Einkommen pro Einwohner"
            )
        else:
            st.metric(
                label="💰 Einkommen 2022",
                value="Keine Daten",
                help="Durchschnittliches Einkommen pro Einwohner"
            )
    
    with col6:
        if 'household_size' in row and pd.notna(row['household_size']):
            st.metric(
                label="👪 Haushaltsgröße (Zensus 2011)",
                value=f"{row['household_size']:.2f}",
                help="Durchschnittliche Personen pro Haushalt"
            )
        else:
            st.metric(
                label="👪 Haushaltsgröße (Zensus 2011)",
                value="Keine Daten",
                help="Durchschnittliche Personen pro Haushalt"
            )

def main():
    # Header
    st.markdown('<h1 class="main-header">Demo Bevölkerungs- und Abfallstatistiken</h1>', unsafe_allow_html=True)
    
    # Load data
    try:
        kreise = load_data()
    except Exception as e:
        st.error(f"Fehler beim Laden der Daten: {e}")
        st.stop()
    
    # Initialize session state for selected region
    if 'selected_region' not in st.session_state:
        # Get unique regions and set default
        unique_regions = kreise["1_variable_attribute_label"].sort_values().unique().tolist()
        default_region = 'Berlin, kreisfreie Stadt' if 'Berlin, kreisfreie Stadt' in unique_regions else unique_regions[0]
        st.session_state.selected_region = default_region
    
    # Initialize click counter to detect new clicks
    if 'click_counter' not in st.session_state:
        st.session_state.click_counter = 0
    
    # Get unique regions
    unique_regions = kreise["1_variable_attribute_label"].sort_values().unique().tolist()
    
    # Region selector at the top
    st.markdown("## 🏘️ Region auswählen")
    
    # Check if region was updated by map click before creating selectbox
    current_region = st.session_state.selected_region
    
    sidebar_region = st.selectbox(
        "Wähle eine Region:",
        options=unique_regions,
        index=unique_regions.index(current_region) if current_region in unique_regions else 0,
        key="top_region_selector"  # Use static key
    )
    
    # Update session state if dropdown selection changes
    if sidebar_region != st.session_state.selected_region:
        st.session_state.selected_region = sidebar_region
        st.session_state.click_counter += 1
    
    st.markdown("---")
    
    # Display metrics at the top
    selected_region = st.session_state.selected_region
    if selected_region:
        # Add 2023 metrics at the top
        st.markdown("### 📈 Aktuelle Kennzahlen")
        display_2023_metrics(kreise, selected_region)
        st.markdown("---")
    
    # Main content layout - Map and Charts side by side
    col1, col2 = st.columns([1.3, 1.7])  # Make chart column wider

    with col1:
        st.markdown("### 🗺️ Deutschland-Übersicht")

        # Year selector for map
        available_years = sorted(kreise["time"].unique(), reverse=True)
        map_year = st.selectbox(
            "Jahr auswählen:",
            options=available_years,
            index=0 if 2023 in available_years else 0,
            key="map_year_selector"
        )

        # Create and display interactive map
        interactive_map = create_interactive_map(
            kreise, 
            var="household_waste_kg_per_capita", 
            year=map_year,
            selected_region=st.session_state.selected_region
        )
        
        # Display map and capture clicks
        map_data = st_folium(
            interactive_map,
            width=500,  # Increased width
            height=700,
            key="folium_map"
        )
        
    with col2:
        if selected_region:
            st.markdown(f"### 📊 Historische Entwicklung der Abfallarten: {selected_region}")

            # Create more compact waste plot for side-by-side layout
            waste_fig = create_waste_plot(kreise, selected_region)
            st.pyplot(waste_fig, width='stretch')  # Use container width for better fit
    
    st.markdown("---")
    
    # Region-specific analysis below
    if selected_region:
        st.subheader(f"Bevölkerungsstatistiken: {selected_region}")

        demo_fig = create_demographic_plots(kreise, selected_region)
        st.pyplot(demo_fig)

    # Footer
    st.markdown("---")
    st.markdown(
        "<div style='text-align: center; color: #666; padding: 1rem;'>"
        "Datenquellen: <br>"
        "Historische Abfall- und Bevölkerungsstatistiken: <a href='https://regionalatlas.statistikportal.de/' target='_blank' style='color: #2E86AB; text-decoration: underline;'>Statistische Ämter des Bundes und der Länder</a>"
        "<br>Bevölkerungsprognose: <a href='https://www.bbsr.bund.de/BBSR/DE/startseite/topmeldungen/bevoelkerungsprognose-2045.html' target='_blank' style='color: #2E86AB; text-decoration: underline;'>BBSR Raumordnungsprognose 2045</a>"
        "</div>",
        unsafe_allow_html=True
    )

if __name__ == "__main__":
    main()