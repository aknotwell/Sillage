import os 
import kagglehub
import pandas as pd
from dotenv import load_dotenv
import logging as log
import sqlalchemy as db 
log.basicConfig(level=log.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


load_dotenv()

kaggle_database_url = os.getenv("KAGGLE_DATABASE_URL")
db_path = os.getenv("SQLITE_DB_PATH")

def download_db(): 
    if not os.getenv("KAGGLE_API_TOKEN"):
        log.error("KAGGLE_API_TOKEN not found, please set in .env file.")
        return None
    log.info("Fetching dataset.")
    
    try: 
        data_dir = kagglehub.dataset_download(f"{kaggle_database_url}")
        log.info(f"Fetch successful. Files downloaded to: {data_dir}")
        return data_dir

    except Exception as e:
        log.exception(f"Exception found: {e}")
        return None

def seed_db(data_dir):
    
    if not data_dir:
        log.error("No data directory provided. Aborting database seed.")
        return
    
    log.info(f"Initialiizing local SQLite db at : {db_path}")
    
    engine = db.create_engine(f"sqlite:///{db_path}")
    csv_files = [f for f in os.listdir(data_dir) if f.endswith(".csv")]
    if not csv_files:
        log.error(f"No CSV files found in {data_dir}.")
    for filename in csv_files:
        table_name = os.path.splitext(filename)[0].lower().replace(" ", "_").replace("-", "_")
        file_path = os.path.join(data_dir, filename)
    try:
        log.info(f"Reading {filename} into DataFrame.")
        df = pd.read_csv(file_path)
        log.info(f"Writing {len(df)} rows to table '{table_name}'.")
        df.to_sql(table_name, engine, if_exists="replace", index=False)
    except Exception as e:
        log.exception(f"Failed to load {filename} into table '{table_name}': {e}") 
    
def main():
    data_dir = download_db()
    if data_dir:
        seed_db(data_dir)

if __name__ == "__main__":
    main()