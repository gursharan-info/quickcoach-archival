# QuickCoach Workout & Check-in Scraper

A simple tool to automatically extract workout data from QuickCoach fitness platform URLs. Perfect for trainers and clients who want to backup, analyze, or export their fitness data.

## 🎯 What This Tool Does

- **Workout Scraping**: Extracts exercise names, sets, reps, rest periods, and workout history
- **Check-in Scraping**: Collects body measurements *(This is not fool proof yet)*
- **CSV/Excel Export**: Saves data in easy-to-use spreadsheet formats
- **Batch Processing**: Handle multiple URLs at once using CSV files

## 📋 Prerequisites (What You Need First)

### 1. Install Git
Git helps you download code from the internet.

**Windows:**
1. Go to https://git-scm.com/download/win
2. Download and install Git for Windows
3. During installation, accept all default settings

**Mac:**
1. Open Terminal (press Cmd+Space, type "Terminal", press Enter)
2. Type: `git --version`
3. If not installed, it will prompt you to install Xcode Command Line Tools

**Linux (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install git
```

### 2. Install Python
Python is the programming language this tool uses.

**Windows:**
1. Go to https://www.python.org/downloads/
2. Download Python 3.8 or newer
3. **IMPORTANT**: Check "Add Python to PATH" during installation
4. Choose "Install Now"

**Mac:**
1. Go to https://www.python.org/downloads/
2. Download Python 3.8 or newer
3. Run the installer and follow the steps

**Linux (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install python3 python3-pip
```

### 3. Verify Installation
Open Terminal (Mac/Linux) or Command Prompt (Windows) and type:
```bash
python --version
git --version
```
You should see version numbers for both.

## 🚀 Quick Start Guide

### Step 1: Download the Code
1. Open Terminal (Mac/Linux) or Command Prompt (Windows)
2. Navigate to where you want the code (e.g., Desktop):
   ```bash
   cd Desktop
   ```
3. Download the code:
   ```bash
   git clone [YOUR_GIT_REPO_URL_HERE]
   cd quickcoach-archival
   ```

### Step 2: Install Required Packages

**Option A: Easy Install (Recommended)**
```bash
pip install -r requirements.txt
playwright install chromium
```

**Option B: Manual Install**
```bash
pip install playwright pandas openpyxl
playwright install chromium
```

### Step 3: Prepare Your URLs

#### Option A: Use CSV File (Recommended)
1. Create a file called `urls.csv` in the project folder
2. Format it like this:
   ```csv
   Program Name, URL
   Day 1, https://app.quickcoach.fit/pt/yourtrainer/plan/abc123
   Day 2, https://app.quickcoach.fit/pt/yourtrainer/plan/def456
   Upper Body, https://app.quickcoach.fit/pt/yourtrainer/plan/ghi789
   ```

#### Option B: Manual Entry
You can enter URLs one by one when prompted.

### Step 4: Login to QuickCoach (Important!)
Before running the scraper, make sure you're logged into your QuickCoach account in your default browser. The scraper will use your existing login session.

### Step 5: Run the Scraper
```bash
python main.py
```

The program will:
1. Ask if you want to use CSV file or enter URLs manually
2. Open a browser window automatically
3. Process each URL using your login session
4. Save results to the `output/` folder

**Note**: The browser window that opens will use a separate session, so you may need to log in again when prompted.

## 📁 Understanding Your Results

After running, you'll find files in the `output/` folder:

### Individual Files (per URL)
- `workout_Day_1_1107_1430.csv` - Workout data for Day 1
- `checkin_Upper_Body_1107_1430.csv` - Body measurements
- `.xlsx` versions of the same files (Excel format)

### File Contents

**Workout Files Include:**
- Program name
- Exercise names
- Sets, Reps, Rest periods
- Workout history (dates and results)

**Check-in Files Include:**
- Bodyweight
- Chest measurements (inches)
- Waist measurements - Upper and Lower (inches)
- Hip measurements (inches)
- Arm measurements - Upper and Forearm (inches)
- Leg measurements - Thighs and Calves (inches)

## 🛠️ Different Ways to Run

### Method 1: Interactive Mode (Easiest)
```bash
python main.py
```
Follow the prompts to choose CSV or manual entry.

### Method 2: Direct CSV Processing
```bash
python scrape_from_csv.py urls.csv
```

## 📝 Creating Your URLs.csv File

### Where to Find QuickCoach URLs
1. Log into your QuickCoach account
2. Navigate to a specific workout or check-in
3. Copy the URL from your browser's address bar
4. It should look like: `https://app.quickcoach.fit/pt/trainername/plan/randomletters`

### CSV File Format
```csv
Program Name, URL
Morning Workout, https://app.quickcoach.fit/pt/trainer/plan/abc123
Evening Cardio, https://app.quickcoach.fit/pt/trainer/plan/def456
Weekly Check-in, https://app.quickcoach.fit/pt/trainer/checkin/ghi789
```

**Tips:**
- Use descriptive program names (they become your file names)
- No special characters in spaces in program names work best
- One URL per line
- Don't include extra commas

## 🔧 Troubleshooting

### "Python not found" Error
- **Windows**: Reinstall Python and check "Add to PATH"
- **Mac/Linux**: Try `python3` instead of `python`

### "Permission denied" Error
```bash
chmod +x main.py
python main.py
```

### "Module not found" Error
Make sure you installed all requirements:
```bash
pip install -r requirements.txt
playwright install chromium
```

Or manually:
```bash
pip install playwright pandas openpyxl
playwright install chromium
```

### Browser Doesn't Open
The scraper opens a browser window to load pages. This is normal! You'll see:
- Chrome browser window opening
- Pages loading automatically
- Progress messages in your terminal

### Empty Results
Check that:
- URLs are correct and accessible
- You're logged into QuickCoach in the same browser
- Internet connection is stable

## 📊 Combining Multiple Files

To merge all individual CSV files into one big file:
```bash
python merge_csvs.py
```

This creates:
- `all_workouts_combined_MMDD_HHMM.csv` - All workout data
- `all_checkins_combined_MMDD_HHMM.csv` - All body measurements

## 🆘 Getting Help

### Common Issues

**Issue**: "No data found"
**Solution**: Make sure you're logged into QuickCoach and the URLs are accessible

**Issue**: "File name too long"
**Solution**: Use shorter program names in your CSV file

**Issue**: "Browser crashes"
**Solution**: Close other applications to free up memory

