#!/usr/bin/env python3
"""
Script to merge individual workout and checkin CSV files into combined files
"""
import os
import pandas as pd
from datetime import datetime
import glob

def merge_workout_csvs():
    """Merge all workout CSV files into a single file"""
    output_dir = "output"
    if not os.path.exists(output_dir):
        print("No output directory found!")
        return

    # Find all workout CSV files
    workout_files = glob.glob(os.path.join(output_dir, "workout_*.csv"))

    if not workout_files:
        print("No workout CSV files found!")
        return

    print(f"Found {len(workout_files)} workout CSV files:")
    for file in workout_files:
        print(f"  - {os.path.basename(file)}")

    # Read and combine all workout files
    all_workouts = []
    for file in workout_files:
        try:
            df = pd.read_csv(file)
            # Add source file column
            df['Source_File'] = os.path.basename(file)
            all_workouts.append(df)
            print(f"  Loaded {len(df)} records from {os.path.basename(file)}")
        except Exception as e:
            print(f"  Error reading {file}: {e}")

    if all_workouts:
        # Combine all dataframes
        combined_df = pd.concat(all_workouts, ignore_index=True)

        # Sort by Program, Workout, History_Date
        if 'Program' in combined_df.columns:
            sort_cols = ['Program']
            if 'Workout' in combined_df.columns:
                sort_cols.append('Workout')
            if 'History_Date' in combined_df.columns:
                sort_cols.append('History_Date')
            combined_df = combined_df.sort_values(sort_cols, na_position='last')

        # Save combined file
        timestamp_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        combined_csv = os.path.join(output_dir, f"all_workouts_combined_{timestamp_str}.csv")
        combined_xlsx = os.path.join(output_dir, f"all_workouts_combined_{timestamp_str}.xlsx")

        combined_df.to_csv(combined_csv, index=False)
        combined_df.to_excel(combined_xlsx, index=False)

        print(f"\nCombined {len(combined_df)} total workout records:")
        print(f"  CSV: {combined_csv}")
        print(f"  XLSX: {combined_xlsx}")

        # Show summary
        if 'Program' in combined_df.columns:
            print(f"\nPrograms found: {combined_df['Program'].nunique()}")
            print(combined_df['Program'].value_counts().to_string())

        if 'Workout' in combined_df.columns:
            print(f"\nTotal unique workouts: {combined_df['Workout'].nunique()}")

    return combined_df if all_workouts else None

def merge_checkin_csvs():
    """Merge all checkin CSV files into a single file"""
    output_dir = "output"

    # Find all checkin CSV files
    checkin_files = glob.glob(os.path.join(output_dir, "checkin_*.csv"))

    if not checkin_files:
        print("No checkin CSV files found!")
        return

    print(f"Found {len(checkin_files)} checkin CSV files:")
    for file in checkin_files:
        print(f"  - {os.path.basename(file)}")

    # Read and combine all checkin files
    all_checkins = []
    for file in checkin_files:
        try:
            df = pd.read_csv(file)
            # Add source file column
            df['Source_File'] = os.path.basename(file)
            all_checkins.append(df)
            print(f"  Loaded {len(df)} records from {os.path.basename(file)}")
        except Exception as e:
            print(f"  Error reading {file}: {e}")

    if all_checkins:
        # Combine all dataframes
        combined_df = pd.concat(all_checkins, ignore_index=True)

        # Sort by Program, Timestamp
        if 'Program' in combined_df.columns:
            sort_cols = ['Program']
            if 'Timestamp' in combined_df.columns:
                sort_cols.append('Timestamp')
            combined_df = combined_df.sort_values(sort_cols, na_position='last')

        # Save combined file
        timestamp_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        combined_csv = os.path.join(output_dir, f"all_checkins_combined_{timestamp_str}.csv")
        combined_xlsx = os.path.join(output_dir, f"all_checkins_combined_{timestamp_str}.xlsx")

        combined_df.to_csv(combined_csv, index=False)
        combined_df.to_excel(combined_xlsx, index=False)

        print(f"\nCombined {len(combined_df)} total checkin records:")
        print(f"  CSV: {combined_csv}")
        print(f"  XLSX: {combined_xlsx}")

    return combined_df if all_checkins else None

def show_file_summary():
    """Show summary of all files in output directory"""
    output_dir = "output"
    if not os.path.exists(output_dir):
        print("No output directory found!")
        return

    print(f"\nFiles in {output_dir}:")
    print("-" * 50)

    all_files = os.listdir(output_dir)
    workout_files = [f for f in all_files if f.startswith("workout_") and f.endswith(".csv")]
    checkin_files = [f for f in all_files if f.startswith("checkin_") and f.endswith(".csv")]
    combined_files = [f for f in all_files if "combined" in f]

    print(f"Individual workout files: {len(workout_files)}")
    for f in sorted(workout_files):
        print(f"  {f}")

    print(f"\nIndividual checkin files: {len(checkin_files)}")
    for f in sorted(checkin_files):
        print(f"  {f}")

    print(f"\nCombined files: {len(combined_files)}")
    for f in sorted(combined_files):
        print(f"  {f}")

def main():
    """Main function to merge all CSV files"""
    print("QuickCoach CSV Merger")
    print("=" * 40)

    show_file_summary()

    print("\n" + "=" * 40)
    print("Merging workout files...")
    workout_df = merge_workout_csvs()

    print("\n" + "=" * 40)
    print("Merging checkin files...")
    checkin_df = merge_checkin_csvs()

    print("\n" + "=" * 40)
    print("Merge complete!")

    if workout_df is not None:
        print(f"✓ Workout files merged: {len(workout_df)} total records")
    else:
        print("✗ No workout files to merge")

    if checkin_df is not None:
        print(f"✓ Checkin files merged: {len(checkin_df)} total records")
    else:
        print("✗ No checkin files to merge")

if __name__ == "__main__":
    main()