# models/educational_session.py
from models import db


class EducationalSession(db.Model):
    __tablename__ = 'educational_sessions'
    session_id = db.Column(db.Integer, primary_key=True)
    coach_id = db.Column(db.Integer, db.ForeignKey('coaches.user_id'))
    nonmember_id = db.Column(db.Integer, db.ForeignKey('nonmembers.user_id'))
    category_level = db.Column(db.String(50))
    focus_area = db.Column(db.String(255))
