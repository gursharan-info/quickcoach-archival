import sys
import os
from scraper import scrape_urls, scrape_from_csv

def gather_urls():
    print("Paste your QuickCoach URLs below (one per line).\nType 'done' and press Enter when finished:")
    urls = []
    while True:
        inp = input("URL: ").strip()
        if inp.lower() == 'done':
            break
        if inp:
            urls.append(inp)
    return urls

def choose_input_method():
    """Let user choose between CSV file and manual URL input"""
    print("QuickCoach Scraper")
    print("=" * 40)
    print("Choose input method:")
    print("1. Use CSV file (recommended)")
    print("2. Enter URLs manually")
    print("")

    # Check if urls.csv exists in current directory
    if os.path.exists("urls.csv"):
        print("Found 'urls.csv' in current directory!")
        default_choice = "1"
        prompt = "Choice (1-2, default=1): "
    else:
        default_choice = "2"
        prompt = "Choice (1-2): "

    while True:
        choice = input(prompt).strip()

        # Use default if nothing entered and default exists
        if not choice and default_choice:
            choice = default_choice

        if choice == "1":
            return "csv"
        elif choice == "2":
            return "manual"
        else:
            print("Please enter 1 or 2")

def get_csv_file_path():
    """Get CSV file path from user"""
    # First check if urls.csv exists in current directory
    if os.path.exists("urls.csv"):
        use_default = input("Use 'urls.csv' in current directory? (Y/n): ").strip()
        if use_default.lower() in ['', 'y', 'yes']:
            return "urls.csv"

    # Ask for custom path
    while True:
        csv_path = input("Enter path to CSV file: ").strip()
        if os.path.exists(csv_path):
            return csv_path
        else:
            print(f"File '{csv_path}' not found. Please try again.")

def main():
    input_method = choose_input_method()

    if input_method == "csv":
        print("\n" + "=" * 40)
        print("CSV File Mode")
        print("=" * 40)

        csv_file_path = get_csv_file_path()
        print(f"Using CSV file: {csv_file_path}")

        try:
            scrape_from_csv(csv_file_path)
            print("\nScraping complete! Check the output/ folder for CSV/XLSX results.")
            print("Run 'python merge_csvs.py' to combine all files if needed.")
        except Exception as e:
            print(f"Error during CSV scraping: {e}")
            sys.exit(1)

    else:  # manual input
        print("\n" + "=" * 40)
        print("Manual URL Mode")
        print("=" * 40)

        urls = gather_urls()
        if not urls:
            print("No URLs provided. Exiting.")
            sys.exit(1)

        scrape_urls(urls)
        print("\nScraping complete! Check the output/ folder for CSV/XLSX results.")

if __name__ == "__main__":
    main()
