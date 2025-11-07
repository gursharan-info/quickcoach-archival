# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

QuickCoach Archival Scraper is a Python-based web scraping tool that extracts workout and check-in data from QuickCoach fitness platform URLs. The project uses Playwright for browser automation and exports data to CSV/XLSX formats.

## Architecture

The codebase follows a simple modular structure:

- **main.py**: Entry point that handles user input for URLs and orchestrates the scraping process
- **scraper.py**: Core scraping logic with separate functions for workout pages and check-in pages
- **utils.py**: Utility functions for file operations (CSV/XLSX export) and folder management
- **output/**: Directory where scraped data files are saved

The scraper uses manual login (user must authenticate in browser) followed by automated data extraction from provided URLs. It differentiates between workout pages and check-in pages based on URL patterns.

## Development Commands

### Environment Setup
```bash
# Install dependencies with Poetry
poetry install

# Or activate existing virtual environment and use pip
source .venv/bin/activate
pip install -r requirements.txt

# Install Playwright browsers (required for scraping)
playwright install chromium
```

### Running the Application
```bash
# Main scraper - prompts for URLs manually
python main.py

# Test with specific URLs
python test_url.py

# Debug page structure
python debug_scraper.py

# Merge individual CSV files
python merge_csvs.py
```

### Dependency Management
```bash
# Add new dependency
poetry add package_name

# Update dependencies
poetry update

# Export requirements.txt
poetry export -f requirements.txt --output requirements.txt
```

## Key Dependencies

- **Playwright**: Browser automation for web scraping
- **Pandas**: Data manipulation and export to CSV/XLSX
- **OpenPyXL**: Excel file writing support

## Data Flow

1. User provides QuickCoach URLs via command line interface
2. **Automated Navigation**: Browser automatically opens and navigates to each URL (no login required)
3. **Smart Loading**: Waits for pages to load properly with multiple strategies:
   - Network idle detection
   - Element presence verification
   - Additional 2-3 second buffer for dynamic content
4. **Sequential Processing**: Processes URLs one at a time, moving to next only when current is complete
5. For each URL, the scraper:
   - Detects page type (workout vs check-in) based on URL keywords
   - For workout pages: Finds workout boxes with checkboxes, extracts workout details, clicks "Last:" links to get history
   - For check-in pages: Extracts body measurement data
   - **Individual File Output**: Saves separate CSV/XLSX files per URL with descriptive names
6. **Optional Merging**: Use merge_csvs.py to combine all individual files into consolidated reports

## Workout Scraping Process

The scraper handles box-style layouts with checkboxes for workout pages:

1. **Program Title**: Extracted from page headers
2. **Workout Boxes**: Finds all boxes containing checkboxes
3. **Workout Details**: For each box, extracts:
   - Workout name (displayed near checkbox)
   - Sets, Reps, and Rest values
4. **History Modal**: Clicks "Last:" link in each workout box to open modal and extract:
   - Historical dates for each workout session
   - Result values from each session
5. **Data Structure**: Creates one CSV row per historical workout entry

## File Structure Patterns

### Individual Files (per URL)
- **Workout files**: `workout_{ProgramName}_{URL_ID}_{timestamp}.csv/.xlsx`
- **Check-in files**: `checkin_{URL_ID}_{timestamp}.csv/.xlsx`

### Combined Files (after merge)
- **All workouts**: `all_workouts_combined_{timestamp}.csv/.xlsx`
- **All check-ins**: `all_checkins_combined_{timestamp}.csv/.xlsx`

### Data Columns
- **Workout data**: Program, Workout, Sets, Reps, Rest, History_Date, History_Result, URL, Scrape_Date
- **Check-in data**: Program, Bodyweight, Chest_inches, Waist_Upper_inches, Waist_Lower_inches, Hip_inches, Arms_Upper_inches, Arms_Forearm_inches, Legs_Thighs_inches, Legs_Calves_inches, URL, Scrape_Date

## Scripts Available

- **main.py**: Interactive scraper with CSV/manual URL input selection
- **scrape_from_csv.py**: Direct CSV-based scraping
- **test_csv_scraper.py**: Test workout CSV scraping
- **test_checkin_scraper.py**: Test check-in scraping functionality
- **merge_csvs.py**: Combines individual CSV files into consolidated reports

## Check-in Scraping

The scraper automatically detects check-in pages and extracts body measurements:

### Supported Measurements
- **Bodyweight**: Weight measurements
- **Chest (inches)**: Chest circumference
- **Waist (Upper/Lower) (inches)**: Upper and lower waist measurements
- **Hip (inches)**: Hip circumference
- **Arms (Upper/Forearm) (inches)**: Upper arm and forearm measurements
- **Legs (Thighs/Calves) (inches)**: Thigh and calf measurements

### Special Handling
- **Body measurements**: Always extracted (never marked as untracked)
- **Qualitative questions**: May show "Last: Untracked" but are not the focus of measurement scraping
  - Diet adherence, missed workouts, sleep quality, motivation levels, stressors, feedback
- **Multi-label detection**: Supports various label formats and input types
- **Flexible field matching**: Handles different naming conventions

### Page Detection
Check-in pages are detected by:
- URL keywords: "checkin", "check-in", "vital", "measurement", "stats"
- Page content: Input fields with weight/measurement placeholders
- Text indicators: Bodyweight, measurement labels, "Last: Untracked"