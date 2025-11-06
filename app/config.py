from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    OPENAI_API_KEY: str
    WHATSAPP_PHONE_NUMBER_ID: str
    WHATSAPP_TOKEN: str
    WHATSAPP_VERIFY_TOKEN: str
    WHATSAPP_APP_SECRET: str
    MS_CLIENT_ID: str
    MS_TENANT_ID: str = "common"
    MS_AUTHORITY: str
    MS_SCOPES: str = "offline_access Calendars.ReadWrite"
    MS_REDIRECT_URI: str
    APP_BASE_URL: str
    DEFAULT_TIMEZONE: str = "America/Montevideo"
    DATABASE_URL: str = "sqlite:///./app.db"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

