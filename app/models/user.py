from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'User'  # Ensure this matches your database table name
    user_id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    surname = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)  # Store plaintext password (not recommended in production)

    # Optional: Represent the object for easier debugging
    def __repr__(self):
        return f'<User {self.first_name} {self.surname}>'

# Add more models like Swimmer, Coach, etc., as required by your app
