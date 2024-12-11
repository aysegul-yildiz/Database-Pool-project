class Config:
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = 'mysql://root:password@db:3306/databasepoolproject'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = 'pool_secret_key'
    WTF_CSRF_ENABLED = False

