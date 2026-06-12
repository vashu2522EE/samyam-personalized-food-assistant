import sys
import os

# Ensure we can import from app
sys.path.append(os.getcwd())

try:
    print("Importing app...")
    from app.main import app
    print("Import successful.")
    
    print("Testing data loading...")
    from app.logic import load_data, df_food
    load_data()
    # Check if data loaded
    from app.logic import df_men, df_women, df_food
    if df_men.empty or df_women.empty or df_food.empty:
        print("Warning: One or more CSVs result in empty DataFrames. Check CSV paths.")
    else:
        print("Data loaded successfully.")

    print("Verification complete. Application is ready to run.")
except ImportError as e:
    print(f"ImportError: {e}")
    sys.exit(1)
except Exception as e:
    print(f"Verification failed: {e}")
    sys.exit(1)
