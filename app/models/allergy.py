from app.extensions import db
from datetime import datetime

class AllergyCategory(db.Model):
    __tablename__ = 'allergy_categories'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False, index=True) # food, skin, medication, environmental, custom
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    icon_name = db.Column(db.String(50), default='shield', nullable=False)
    display_order = db.Column(db.Integer, default=0, nullable=False)

    allergens = db.relationship('Allergen', backref='category', cascade='all, delete-orphan', lazy='dynamic')
    user_allergies = db.relationship('UserAllergy', backref='category', lazy='dynamic')

    def __repr__(self):
        return f"<AllergyCategory code='{self.code}' name='{self.name}'>"


class Allergen(db.Model):
    __tablename__ = 'allergens'

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey('allergy_categories.id', ondelete='CASCADE'), nullable=False, index=True)
    canonical_name = db.Column(db.String(100), nullable=False, index=True)
    scientific_name = db.Column(db.String(150), nullable=True)
    severity_default = db.Column(db.String(50), default='moderate', nullable=False) # mild, moderate, severe, anaphylactic
    description = db.Column(db.Text, nullable=True)

    aliases = db.relationship('AllergenAlias', backref='allergen', cascade='all, delete-orphan', lazy='dynamic')
    user_allergies = db.relationship('UserAllergy', backref='allergen', lazy='dynamic')

    def __repr__(self):
        return f"<Allergen id={self.id} name='{self.canonical_name}'>"


class AllergenAlias(db.Model):
    __tablename__ = 'allergen_aliases'

    id = db.Column(db.Integer, primary_key=True)
    allergen_id = db.Column(db.Integer, db.ForeignKey('allergens.id', ondelete='CASCADE'), nullable=False, index=True)
    alias_name = db.Column(db.String(150), nullable=False, index=True)
    match_type = db.Column(db.String(50), default='exact', nullable=False) # exact, substring

    def __repr__(self):
        return f"<AllergenAlias alias='{self.alias_name}' allergen_id={self.allergen_id}>"


class UserAllergy(db.Model):
    __tablename__ = 'user_allergies'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey('allergy_categories.id', ondelete='RESTRICT'), nullable=False, index=True)
    allergen_id = db.Column(db.Integer, db.ForeignKey('allergens.id', ondelete='SET NULL'), nullable=True, index=True)
    custom_name = db.Column(db.String(150), nullable=True)
    severity = db.Column(db.String(50), default='moderate', nullable=False) # mild, moderate, severe, anaphylactic
    is_diagnosed = db.Column(db.Boolean, default=False, nullable=False)
    reaction_history = db.Column(db.Text, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    @property
    def display_name(self):
        if self.allergen:
            return self.allergen.canonical_name
        if self.allergen_id:
            alg = db.session.get(Allergen, self.allergen_id)
            if alg:
                return alg.canonical_name
        return self.custom_name or "Unspecified Allergen"

    def __repr__(self):
        return f"<UserAllergy id={self.id} user_id={self.user_id} name='{self.display_name}'>"
