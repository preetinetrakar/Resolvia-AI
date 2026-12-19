
import os
from pathlib import Path
from dotenv import load_dotenv

# Find project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load environment variables
load_dotenv(PROJECT_ROOT / ".env")


class Settings:

    def __init__(self):

        self.app_name = os.getenv(
            "APP_NAME", "Resolvia AI"
        )

        self.model_provider = os.getenv(
            "MODEL_PROVIDER", "google"
        )

        self.model_name = os.getenv(
            "MODEL_NAME", "gemini-2.5-flash"
        )

        self.google_api_key = os.getenv(
            "GOOGLE_API_KEY", ""
        )

        self.anthropic_api_key = os.getenv(
            "ANTHROPIC_API_KEY", ""
        )

        self.database_url = os.getenv(
            "DATABASE_URL",
            "sqlite:///./data/resolvia.db"
        )

        self.secret_key = os.getenv("SECRET_KEY", "2s5BrkhqtSW3Ef0N90SmZe-zjoE1FLoUJqb1Aq8uU6M5zxW_BdYFXS44K0WQKvdx")


    def validate_provider(self):

        if self.model_provider not in (
            "google", "anthropic"
        ):
            raise ValueError("Invalid model provider")

        if (
            self.model_provider == "google"
            and not self.google_api_key
        ):
            raise ValueError("Google API key is missing")

        if (
            self.model_provider == "anthropic"
            and not self.anthropic_api_key
        ):
            raise ValueError("Anthropic API key is missing")


settings = Settings()
