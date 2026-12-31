from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "postgresql+psycopg://cs2:cs2@localhost:5432/cs2"
    redis_url: str = "redis://localhost:6379/0"
    public_url: str = "http://localhost:8000"  # tashqi manzil, Steam shu yerga qaytaradi
    data_dir: str = "/data"
    max_upload_mb: int = 600
    max_demo_mb: int = 2000
    parse_timeout: int = 600
    parse_memory_mb: int = 6000
    session_days: int = 30
    steam_api_key: str = ""  # bo'lmasa avatar va nom olinmaydi
    smtp_host: str = ""  # bo'lmasa email orqali ro'yxatdan o'tish yopiq
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    mail_from: str = ""

    @property
    def secure(self) -> bool:
        return self.public_url.startswith("https://")


settings = Settings()
