from flask import Blueprint, render_template, redirect, url_for, flash, request, abort, jsonify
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

    # Pre-fetch all standard allergens grouped by category for quick-select
    all_allergens = Allergen.query.order_by(Allergen.canonical_name).all()
    allergens_by_category = {cat.code: [] for cat in categories}
    for a in all_allergens:
        if a.category and a.category.code in allergens_by_category:
            allergens_by_category[a.category.code].append(a)

    # Set of saved standard allergen IDs
    saved_allergen_ids = {ua.allergen_id for ua in user_allergies if ua.allergen_id}

    # Group saved user allergies by category code
    grouped = {cat.code: [] for cat in categories}
    for ua in user_allergies:
        if ua.category and ua.category.code in grouped:
            grouped[ua.category.code].append(ua)

    return render_template(
        'profile/index.html',
        categories=categories,
        allergens_by_category=allergens_by_category,
        saved_allergen_ids=saved_allergen_ids,
        grouped_allergies=grouped,
        total_count=len(user_allergies)
    )

@profile_bp.route('/save-bulk', methods=['POST'])
@login_required
def save_bulk():
    """
    Saves multiple selected standard allergens in a single action, preventing duplicates.
    Optionally removes unselected items if sync_mode is 'full'.
    """
    selected_ids = request.form.getlist('selected_allergen_ids', type=int)
    sync_mode = request.form.get('sync_mode', 'add_only')

    all_allergens = {a.id: a for a in Allergen.query.all()}
    current_allergies = UserAllergy.query.filter_by(user_id=current_user.id).all()
    current_by_allergen_id = {ua.allergen_id: ua for ua in current_allergies if ua.allergen_id}

    added_count = 0
    removed_count = 0

    # Add newly selected standard allergens
    for alg_id in selected_ids:
        if alg_id in all_allergens and alg_id not in current_by_allergen_id:
            alg = all_allergens[alg_id]
            new_ua = UserAllergy(
                user_id=current_user.id,
                category_id=alg.category_id,
                allergen_id=alg.id,
                severity=alg.severity_default,
                is_diagnosed=False
            )
            db.session.add(new_ua)
            added_count += 1

    # Remove unselected standard allergens if in full sync mode
    if sync_mode == 'full':
        for alg_id, ua in current_by_allergen_id.items():
            if alg_id not in selected_ids:
                db.session.delete(ua)
                removed_count += 1

    db.session.commit()

    messages = []
    if added_count > 0:
        messages.append(f"Added {added_count} allergen{'s' if added_count > 1 else ''}")
    if removed_count > 0:
        messages.append(f"Removed {removed_count} allergen{'s' if removed_count > 1 else ''}")

    if not messages:
        flash("Your allergy profile was already up to date.", "info")
    else:
        flash(f"Profile updated successfully: {', '.join(messages)}.", "success")

    return redirect(url_for('profile.index'))

@profile_bp.route('/api/toggle', methods=['POST'])
@login_required
def api_toggle():
    """
    Interactive JSON toggle endpoint for immediate selection/deselection of standard allergens.
    """
    data = request.get_json(silent=True) or {}
    allergen_id = data.get('allergen_id')

    if not allergen_id:
        return jsonify({'success': False, 'message': 'Allergen ID is required.'}), 400

    alg = db.session.get(Allergen, allergen_id)
    if not alg:
        return jsonify({'success': False, 'message': 'Allergen not found in database.'}), 404

    existing = UserAllergy.query.filter_by(user_id=current_user.id, allergen_id=allergen_id).first()

    if existing:
        # Deselect / Remove
        name = existing.display_name
        db.session.delete(existing)
        db.session.commit()
        new_total = UserAllergy.query.filter_by(user_id=current_user.id).count()
        return jsonify({
            'success': True,
            'action': 'removed',
            'allergen_id': allergen_id,
            'name': name,
            'total_count': new_total,
            'message': f"Removed '{name}' from your allergy profile."
        })
    else:
        # Select / Add with deduplication guarantee
        new_ua = UserAllergy(
            user_id=current_user.id,
            category_id=alg.category_id,
            allergen_id=alg.id,
            severity=alg.severity_default,
            is_diagnosed=False
        )
        db.session.add(new_ua)
        db.session.commit()
        new_total = UserAllergy.query.filter_by(user_id=current_user.id).count()
        return jsonify({
            'success': True,
            'action': 'added',
            'allergen_id': allergen_id,
            'name': alg.canonical_name,
            'severity': alg.severity_default,
            'total_count': new_total,
            'message': f"Added '{alg.canonical_name}' to your allergy profile."
        })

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

        # Strict deduplication check
        existing = None
        if allergen_id_val:
            existing = UserAllergy.query.filter_by(user_id=current_user.id, allergen_id=allergen_id_val).first()
        elif custom_name_val:
            existing = UserAllergy.query.filter(
                UserAllergy.user_id == current_user.id,
                UserAllergy.category_id == form.category_id.data,
                db.func.lower(UserAllergy.custom_name) == custom_name_val.lower()
            ).first()

        if existing:
            flash(f"'{existing.display_name}' is already in your allergy profile. You can edit its severity or symptoms below.", "info")
            return redirect(url_for('profile.edit', allergy_id=existing.id))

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
