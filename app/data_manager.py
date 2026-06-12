import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class DataManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DataManager, cls).__new__(cls)
            cls._instance.load_data()
        return cls._instance

    def load_data(self):
        self.men_df = pd.read_csv(os.path.join(BASE_DIR, "men_clean.csv"))
        self.women_df = pd.read_csv(os.path.join(BASE_DIR, "women_clean.csv"))
        self.food_df = pd.read_csv(os.path.join(BASE_DIR, "food_clean.csv"))
        
        # Normalize columns if needed
        self.food_df['food_name'] = self.food_df['food_name'].astype(str)
        self.food_df['helps_increase'] = self.food_df['helps_increase'].fillna('')
        self.food_df['helps_decrease'] = self.food_df['helps_decrease'].fillna('')

    def get_reference_range(self, gender: str, biomarker_name: str):
        df = self.men_df if gender.lower() == 'male' else self.women_df
        # Fuzzy match or exact match logic here. For now exact match on normalized name.
        row = df[df['biomarker'].str.lower() == biomarker_name.lower()]
        if not row.empty:
            return row.iloc[0].to_dict()
        return None

    def get_all_foods(self):
        return self.food_df

data_manager = DataManager()
