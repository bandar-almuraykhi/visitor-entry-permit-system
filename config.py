# Import Required Modules
import os
from dotenv import load_dotenv

# Load Environment Variables
load_dotenv()


# Application Configuration
class Config:

    # Flask Configuration
    SECRET_KEY = os.getenv("SECRET_KEY")

    # MySQL Configuration
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_NAME = os.getenv("DB_NAME")