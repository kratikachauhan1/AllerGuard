from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app.extensions import db
from app.models.allergy import AllergyCategory, Allergen, UserAllergy
from app.profile.forms import AllergyEntryForm

profile_bp = Blueprint('profile', __name__)

@profile_bp.route('/')
@login_required
def index():
    categories = AllergyCategory.query.order_by(AllergyCategory.display_order).all()
    user_allergies = UserAllergy.query.filter_by(user_id=current_user.id).all()

    # Group allergies by category code
    grouped = {cat.code: [] for cat in categories}
    for ua in user_allergies:
        if ua.category and ua.category.code in grouped:
            grouped[ua.category.code].append(ua)

    return render_template(
        'profile/index.html',
        categories=categories,
        grouped_allergies=grouped,
        total_count=len(user_allergies)
    )

@profile_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = AllergyEntryForm()
    categories = AllergyCategory.query.order_by(AllergyCategory.display_order).all()
    form.category_id.choices = [(c.id, c.name) for c in categories]

    # Populate allergens dropdown (with 0 as 'Custom / Unlisted')
    allergens = Allergen.query.order_by(Allergen.canonical_name).all()
    form.allergen_id.choices = [(0, '-- Custom / Unlisted Allergen --')] + [(a.id, f"{a.canonical_name} ({a.category.name})") for a in allergens]

    selected_cat_code = request.args.get('category')
    if request.method == 'GET' and selected_cat_code:
        matching_cat = AllergyCategory.query.filter_by(code=selected_cat_code).first()
        if matching_cat:
            form.category_id.data = matching_cat.id

    if form.validate_on_submit():
        allergen_id_val = form.allergen_id.data if form.allergen_id.data != 0 else None
        custom_name_val = form.custom_name.data.strip() if form.custom_name.data else None

        if not allergen_id_val and not custom_name_val:
            flash("Please either select a standard allergen or enter a custom allergen name.", "warning")
            return render_template('profile/add.html', form=form)

        user_allergy = UserAllergy(
            user_id=current_user.id,
            category_id=form.category_id.data,
            allergen_id=allergen_id_val,
            custom_name=custom_name_val,
            severity=form.severity.data,
            is_diagnosed=form.is_diagnosed.data,
            reaction_history=form.reaction_history.data.strip() if form.reaction_history.data else None,
            notes=form.notes.data.strip() if form.notes.data else None
        )

        db.session.add(user_allergy)
        db.session.commit()
        flash(f"'{user_allergy.display_name}' has been added to your allergy profile.", "success")
        return redirect(url_for('profile.index'))

    return render_template('profile/add.html', form=form)

@profile_bp.route('/edit/<int:allergy_id>', methods=['GET', 'POST'])
@login_required
def edit(allergy_id):
    allergy = UserAllergy.query.get_or_404(allergy_id)

    # Ownership enforcement
    if allergy.user_id != current_user.id:
        abort(403)

    form = AllergyEntryForm()
    categories = AllergyCategory.query.order_by(AllergyCategory.display_order).all()
    form.category_id.choices = [(c.id, c.name) for c in categories]
    allergens = Allergen.query.order_by(Allergen.canonical_name).all()
    form.allergen_id.choices = [(0, '-- Custom / Unlisted Allergen --')] + [(a.id, f"{a.canonical_name} ({a.category.name})") for a in allergens]

    if form.validate_on_submit():
        allergen_id_val = form.allergen_id.data if form.allergen_id.data != 0 else None
        custom_name_val = form.custom_name.data.strip() if form.custom_name.data else None

        if not allergen_id_val and not custom_name_val:
            flash("Please either select a standard allergen or enter a custom allergen name.", "warning")
            return render_template('profile/edit.html', form=form, allergy=allergy)

        allergy.category_id = form.category_id.data
        allergy.allergen_id = allergen_id_val
        allergy.custom_name = custom_name_val
        allergy.severity = form.severity.data
        allergy.is_diagnosed = form.is_diagnosed.data
        allergy.reaction_history = form.reaction_history.data.strip() if form.reaction_history.data else None
        allergy.notes = form.notes.data.strip() if form.notes.data else None

        db.session.commit()
        flash(f"Updated allergy details for '{allergy.display_name}'.", "success")
        return redirect(url_for('profile.index'))

    elif request.method == 'GET':
        form.category_id.data = allergy.category_id
        form.allergen_id.data = allergy.allergen_id or 0
        form.custom_name.data = allergy.custom_name
        form.severity.data = allergy.severity
        form.is_diagnosed.data = allergy.is_diagnosed
        form.reaction_history.data = allergy.reaction_history
        form.notes.data = allergy.notes

    return render_template('profile/edit.html', form=form, allergy=allergy)

@profile_bp.route('/delete/<int:allergy_id>', methods=['POST'])
@login_required
def delete(allergy_id):
    allergy = UserAllergy.query.get_or_404(allergy_id)

    # Ownership check
    if allergy.user_id != current_user.id:
        abort(403)

    name = allergy.display_name
    db.session.delete(allergy)
    db.session.commit()
    flash(f"'{name}' has been removed from your allergy profile.", "info")
    return redirect(url_for('profile.index'))
