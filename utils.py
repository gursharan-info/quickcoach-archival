import os
from datetime import datetime
import pandas as pd

def ensure_output_folder():
    if not os.path.exists("output"):
        os.makedirs("output")

def write_to_csv(data, filename):
    ensure_output_folder()
    df = pd.DataFrame(data)
    df.to_csv(os.path.join("output", filename), index=False)

def write_to_xlsx(data, filename):
    ensure_output_folder()
    df = pd.DataFrame(data)
    df.to_excel(os.path.join("output", filename), index=False)

def timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def safe_filename(name, max_length=50):
    """Create a safe filename with length limit"""
    # Remove/replace unsafe characters
    safe_name = "".join(c for c in name if c.isalnum() or c in (' ', '-', '_', '.')).rstrip()
    safe_name = safe_name.replace(' ', '_')

    # Limit length
    if len(safe_name) > max_length:
        safe_name = safe_name[:max_length]

    return safe_name
