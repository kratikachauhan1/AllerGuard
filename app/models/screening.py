from app.extensions import db
from datetime import datetime

class Screening(db.Model):
    __tablename__ = 'screenings'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=True, index=True)
    screening_type = db.Column(db.String(50), nullable=False, index=True) # food, cosmetics, medication
    product_name = db.Column(db.String(200), nullable=True)
    raw_input_text = db.Column(db.Text, nullable=False)
    image_path = db.Column(db.String(255), nullable=True)
    ocr_confidence = db.Column(db.Float, nullable=True)
    risk_level = db.Column(db.String(50), default='none_detected', nullable=False) # none_detected, warning, high_risk
    summary = db.Column(db.Text, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)

    matches = db.relationship('ScreeningMatch', backref='screening', cascade='all, delete-orphan', lazy='joined')

    def __repr__(self):
        return f"<Screening id={self.id} type='{self.screening_type}' risk='{self.risk_level}'>"


class ScreeningMatch(db.Model):
    __tablename__ = 'screening_matches'

    id = db.Column(db.Integer, primary_key=True)
    screening_id = db.Column(db.Integer, db.ForeignKey('screenings.id', ondelete='CASCADE'), nullable=False, index=True)
    matched_term = db.Column(db.String(150), nullable=False)
    matched_allergen_name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    match_type = db.Column(db.String(50), nullable=False) # direct_ingredient, precautionary_statement, alias, cross_reactivity
    severity = db.Column(db.String(50), default='warning', nullable=False) # info, warning, danger
    explanation = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f"<ScreeningMatch id={self.id} term='{self.matched_term}' match='{self.matched_allergen_name}'>"
