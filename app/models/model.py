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

class Pool(db.Model):
    __tablename__ = 'Pool'  # Matches the SQL table name exactly
    pool_id = db.Column(db.Integer, primary_key=True)
    pool_type = db.Column(db.String(50))
    depth = db.Column(db.Numeric(5, 2))
    length = db.Column(db.Numeric(5, 2))
    width = db.Column(db.Numeric(5, 2))
    capacity = db.Column(db.Integer)

class Lane(db.Model):
    __tablename__ = 'Lane'  # Matches the SQL table name exactly
    lane_id = db.Column(db.Integer, primary_key=True)
    pool_id = db.Column(db.Integer, db.ForeignKey('Pool.pool_id'), primary_key=True, nullable=False)

    pool = db.relationship('Pool', backref=db.backref('lanes', lazy=True))

class Session(db.Model):
    __tablename__ = 'Session'
    session_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    medical_restriction = db.Column(db.Text)
    lane_id = db.Column(db.Integer, db.ForeignKey('Lane.lane_id'), nullable=False)
    pool_id = db.Column(db.Integer, db.ForeignKey('Pool.pool_id'), nullable=False)

    # Relationships
    lane = db.relationship('Lane', backref=db.backref('sessions', lazy=True))
    pool = db.relationship('Pool', backref=db.backref('sessions', lazy=True))


class EducationalSession(db.Model):
    __tablename__ = 'Educational_Session'
    session_id = db.Column(db.Integer, primary_key=True)
    coach_id = db.Column(db.Integer, db.ForeignKey('coaches.user_id'))
    nonmember_id = db.Column(db.Integer, db.ForeignKey('nonmembers.user_id'))
    category_level = db.Column(db.String(50))
    focus_area = db.Column(db.String(255))



class Book(db.Model):
    __tablename__ = 'Book'
    member_id = db.Column(db.Integer, db.ForeignKey('members.user_id'), primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('sessions.session_id'), primary_key=True)
    booking_date = db.Column(db.Date)
