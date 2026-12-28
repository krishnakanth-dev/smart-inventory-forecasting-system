import os
from dotenv import load_dotenv
from sqlalchemy.engine import URL
from datetime import timedelta

load_dotenv()


class Config:
    APP_ENV = os.getenv("APP_ENV", "development").lower()

    SECRET_KEY = os.getenv("SECRET_KEY")

    if not SECRET_KEY:
        raise RuntimeError(
            "SECRET_KEY is missing from the .env file."
        )

    # Select database
    USE_TEST_DATABASE = (
        os.getenv("SIFS_USE_TEST_DB", "false").lower() == "true"
    )

    if USE_TEST_DATABASE:
        DB_NAME = os.getenv("DB_TEST_NAME")

        if not DB_NAME:
            raise RuntimeError(
                "DB_TEST_NAME is missing from the .env file."
            )
    else:
        DB_NAME = os.getenv("DB_NAME")

    SQLALCHEMY_DATABASE_URI = URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=DB_NAME
    )

    # Database connection pool settings
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300
    }

    # TiDB Cloud TLS configuration (production only)
    if APP_ENV == "production":
        CA_CERT_PATH = os.path.abspath(
            os.path.join(
                os.path.dirname(__file__),
                "..",
                "certs",
                "isrgrootx1.pem"
            )
        )

        if not os.path.isfile(CA_CERT_PATH):
            raise RuntimeError(
                "TiDB CA certificate is missing."
            )

        SQLALCHEMY_ENGINE_OPTIONS["connect_args"] = {
            "ssl_ca": CA_CERT_PATH,
            "ssl_verify_cert": True,
            "ssl_verify_identity": True
        }

    SQLALCHEMY_TRACK_MODIFICATIONS = False


    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")

    if not JWT_SECRET_KEY:
        raise RuntimeError(
            "JWT_SECRET_KEY is missing from the .env file."
        )
    # JWT token expiry settings
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=30)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)
    # =====================================
    # EMAILJS CONFIGURATION
    # =====================================

    EMAILJS_SERVICE_ID = os.getenv("EMAILJS_SERVICE_ID")
    EMAILJS_TEMPLATE_ID = os.getenv("EMAILJS_TEMPLATE_ID")
    EMAILJS_PUBLIC_KEY = os.getenv("EMAILJS_PUBLIC_KEY")
    EMAILJS_PRIVATE_KEY = os.getenv("EMAILJS_PRIVATE_KEY")

    # EmailJS API endpoint
    EMAILJS_API_URL = "https://api.emailjs.com/api/v1.0/email/send"

    # Password reset token expiry
    RESET_TOKEN_EXPIRY_MINUTES = 15

    # Frontend URL
    FRONTEND_URL = os.getenv(
        "FRONTEND_URL",
        "http://localhost:5173"
    )