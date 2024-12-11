from models import db


class Session(db.Model):
    __tablename__ = 'sessions'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    medical_restriction = db.Column(db.Text)
    lane_id = db.Column(db.Integer, db.ForeignKey('lanes.id'))
    pool_id = db.Column(db.Integer, db.ForeignKey('pools.id'))
