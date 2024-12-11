from models import db


class Book(db.Model):
    __tablename__ = 'books'
    member_id = db.Column(db.Integer, db.ForeignKey('members.user_id'), primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('sessions.session_id'), primary_key=True)
    booking_date = db.Column(db.Date)
