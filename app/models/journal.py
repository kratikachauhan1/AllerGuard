from app.extensions import db
from datetime import datetime, date

class JournalEntry(db.Model):
    __tablename__ = 'journal_entries'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    entry_date = db.Column(db.Date, default=date.today, nullable=False, index=True)
    category = db.Column(db.String(50), default='general', nullable=False) # food, skin, medication, environmental, general
    suspected_triggers = db.Column(db.String(255), nullable=True)
    symptoms = db.Column(db.Text, nullable=False)
    severity = db.Column(db.String(50), default='mild', nullable=False) # mild, moderate, severe
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<JournalEntry id={self.id} user_id={self.user_id} date={self.entry_date}>"


class EnvironmentalLog(db.Model):
    __tablename__ = 'environmental_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    log_date = db.Column(db.Date, default=date.today, nullable=False, index=True)
    trigger_type = db.Column(db.String(100), nullable=False) # pollen, dust_mites, mold, pet_dander, air_quality, custom
    custom_trigger_name = db.Column(db.String(100), nullable=True)
    intensity = db.Column(db.String(50), default='moderate', nullable=False) # low, moderate, high, severe
    symptoms = db.Column(db.String(255), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<EnvironmentalLog id={self.id} user_id={self.user_id} trigger={self.trigger_type}>"
