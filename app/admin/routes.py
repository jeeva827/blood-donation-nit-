from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required

from .. import db
from ..models import User
from ..utils import roles_required

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


@admin_bp.route('/users', methods=['GET', 'POST'])
@login_required
@roles_required('admin')
def users():
    if request.method == 'POST':
        user_id = int(request.form.get('user_id'))
        role = request.form.get('role')
        user = User.query.get(user_id)
        if not user:
            flash('User not found', 'danger')
            return redirect(url_for('admin.users'))
        user.role = role
        db.session.commit()
        flash('Role updated', 'success')
        return redirect(url_for('admin.users'))
    users_list = User.query.order_by(User.created_at.desc()).all()
    roles = ['admin', 'technician', 'inventory', 'hospital', 'staff']
    return render_template('admin_users.html', users=users_list, roles=roles)





