from models import db


class User(db.Model):
    __tablename__ = 'User'  # Ensure this matches your database table name
    user_id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    surname = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)  # Store plaintext password (not recommended in production)
    date_of_birth = db.Column(db.Date) 
    medical_conditions = db.Column(db.Text)
    blood_type = db.Column(db.String(3))  

    # Represents the object for debugging
    def __repr__(self):
        return f'<User {self.first_name} {self.surname}>'

# May add more models like Swimmer, Coach
