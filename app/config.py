class Config:
    DEBUG = True
    MYSQL_HOST = 'db'           # Name of the MySQL service in Docker Compose
    MYSQL_USER = 'root'         # MySQL username
    MYSQL_PASSWORD = 'password' # MySQL root password
    MYSQL_DB = 'databasepoolproject'  # Name of the database
    MYSQL_PORT = 3306           # Port MySQL listens on
    SECRET_KEY = 'pool_secret_key'
    WTF_CSRF_ENABLED = False
