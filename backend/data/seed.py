import os 
import kagglehub
import pandas as pd
from dotenv import load_dotenv
import logging as log
import sqlalchemy as db 
import re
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
        return
    if "fra_perfumes.csv" in csv_files:
        load_fra_perfumes("fra_perfumes.csv", data_dir, engine)
    else:
        log.error("Master file 'fra_perfumes.csv' missing. Aborting seed.")
        return

    if "fra_cleaned.csv" in csv_files:
        load_fra_cleaned("fra_cleaned.csv", data_dir, engine)
    else:
        log.warning("Secondary file 'fra_cleaned.csv' not found.")

    log.info("All csv files have been processed.")


def load_fra_perfumes(filename,data_dir,engine):
        table_name = os.path.splitext(filename)[0].lower().replace(" ", "_").replace("-", "_")
        file_path = os.path.join(data_dir, filename)
        # Loads imported csv into .db, also cleans name column.
        try:
            log.info(f"Reading {filename}.")
            df = pd.read_csv(file_path,encoding='utf-8')
            
            log.info("Cleaning database.")
            df.columns = df.columns.str.lower().str.replace(' ', '_')

            total_before = len(df)
            df = df.drop_duplicates(subset=['url'])
            log.info(f"Dropped {total_before - len(df)} duplicate URLs from the source file.")

            pattern = re.compile(r'\s*(for women and men|for women|for men)$',re.IGNORECASE)
            if  'name' in df.columns:
                df['name'] = df['name'].str.replace(pattern,'',regex=True).str.strip()
            else:
                log.error("Name column not found")
                return
            if 'rating_value' in df.columns:
                df['rating_value'] = pd.to_numeric(df['rating_value'], errors='coerce')
            if 'rating_count' in df.columns:
                df['rating_count'] = df['rating_count'].astype(str).str.replace(',', '')
                df['rating_count'] = pd.to_numeric(df['rating_count'], errors='coerce').fillna(0).astype(int)

            with engine.begin() as conn:
                log.info("Creating db.")
                conn.execute(db.text(f"""
                    CREATE TABLE IF NOT EXISTS {table_name} (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT,
                        gender TEXT,
                        rating_value REAL,
                        rating_count INTEGER,
                        main_accords TEXT,
                        perfumers TEXT,
                        description TEXT,
                        url TEXT UNIQUE
                    );
                """))
                log.info("Deleting old data")
                conn.execute(db.text(f"DELETE FROM {table_name};"))
                # Adding index for autocomplete: 
                conn.execute(db.text(f"CREATE INDEX IF NOT EXISTS idx_perfumes_name ON {table_name}(name);"))
                
                log.info(f"Writing {len(df)} rows to table '{table_name}'.")
                df_to_write = df.drop(columns=['id'], errors='ignore')
                df_to_write.to_sql(table_name, con=conn, if_exists="append", index=False)            
                
        except Exception as e:
            log.exception(f"Failed to load {filename} into table '{table_name}': {e}") 
        
def load_fra_cleaned(filename,data_dir,engine,parent_table_name="fra_perfumes"):
    table_name = "frag_extra_info"
    file_path = os.path.join(data_dir,filename)


    try:

        log.info(f"Reading {filename}.")    
        df = pd.read_csv(file_path,encoding='cp1252',sep=';')
        df.columns = df.columns.str.lower().str.replace(' ', '_')

        if 'url' not in df.columns:
            log.error("Couldn't find url column.")

        df['url'] = df['url'].astype(str).str.strip().str.lower()
        df = df.drop_duplicates(subset=['url'])
        log.info("Fetching Master IDs and URLs from fra_perfumes.")
        
        
        with engine.begin() as conn:
            df_parent = pd.read_sql(f"SELECT id, url FROM {parent_table_name}",con=conn)
            df_parent['url'] = df_parent['url'].astype(str).str.strip().str.lower()
        
            df_merge = pd.merge(df,df_parent, on='url', how='inner')
        
            #Dropped perfume, as perfume can be acessed by joining on fra perfume.
            df_to_write = df_merge.drop(columns=['perfume'], errors='ignore')

            conn.execute(db.text("PRAGMA foreign_keys = ON;"))
            conn.execute(db.text(f"""
                CREATE TABLE IF NOT EXISTS {table_name} (
                    id INTEGER PRIMARY KEY, 
                    url TEXT,
                    brand TEXT,
                    country TEXT,
                    gender TEXT,
                    rating_value REAL,
                    rating_count INTEGER,
                    year INTEGER,
                    top TEXT,
                    middle TEXT,
                    base TEXT,
                    perfumer1 TEXT,
                    perfumer2 TEXT,
                    mainaccord1 TEXT,
                    mainaccord2 TEXT,
                    mainaccord3 TEXT,
                    mainaccord4 TEXT,
                    mainaccord5 TEXT,
                    FOREIGN KEY (id) REFERENCES {parent_table_name}(id) ON DELETE CASCADE
                );
            """))

            log.info(f"Deleting old data from {table_name}")
            conn.execute(db.text(f"DELETE FROM {table_name};"))
            
            log.info(f"Writing {len(df_to_write)} rows to table '{table_name}'.")
            df_to_write.to_sql(table_name, con=conn, if_exists="append", index=False)
    except Exception as e:
        log.exception(f"Failed to load {filename} into table '{table_name}': {e}") 


    
def main():
    data_dir = download_db()
    if data_dir:
        seed_db(data_dir)

if __name__ == "__main__":
    main()