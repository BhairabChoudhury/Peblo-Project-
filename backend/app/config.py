import os
from dotenv import load_dotenv

# Load .env file if it exists
load_dotenv()

class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/peblo_tv")
    JWT_SECRET: str = os.getenv("JWT_SECRET", "supersecretjwtkey_please_change_in_production")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120"))
    
    # Path where assets are stored locally (both uploaded image files and the catalogue JSON)
    STORAGE_DIR: str = os.getenv(
        "STORAGE_DIR", 
        r"c:\Users\BHAIRAB CHOUDHURY\OneDrive\Apps\New  Netflix  project\assets"
    )
    
    # Path to reference.json file
    REFERENCE_JSON_PATH: str = os.getenv(
        "REFERENCE_JSON_PATH", 
        r"c:\Users\BHAIRAB CHOUDHURY\OneDrive\Apps\New  Netflix  project\reference.json"
    )
    
    # Path to seed_shows.json file
    SEED_SHOWS_PATH: str = os.getenv(
        "SEED_SHOWS_PATH", 
        r"c:\Users\BHAIRAB CHOUDHURY\OneDrive\Apps\New  Netflix  project\seed_shows.json"
    )

settings = Settings()
