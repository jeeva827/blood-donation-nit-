from flask import Blueprint, render_template, request, redirect, url_for, flash, Response
from flask_login import login_required
from ..utils import roles_required
from datetime import datetime

from .. import db
from ..models import Donor, Donation, Component, Hospital, Request, Issue, calculate_expiry

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    return redirect(url_for('main.dashboard'))


@main_bp.route('/dashboard')
@login_required
def dashboard():
    # Basic counts
    donors_count = Donor.query.count()
    components_available = Component.query.filter_by(is_available=True).count()
    pending_requests = Request.query.filter_by(status='pending').count()
    hospitals_count = Hospital.query.count()
    
    # Blood group distribution
    blood_groups = db.session.query(Donor.blood_group, db.func.count(Donor.id)).group_by(Donor.blood_group).all()
    blood_group_data = {bg: count for bg, count in blood_groups}
    
    # Component types distribution
    component_types = db.session.query(Component.type, db.func.count(Component.id)).filter_by(is_available=True).group_by(Component.type).all()
    component_data = {ct: count for ct, count in component_types}
    
    # Recent donations
    recent_donations = Donation.query.order_by(Donation.created_at.desc()).limit(5).all()
    
    # Recent requests
    recent_requests = Request.query.order_by(Request.created_at.desc()).limit(5).all()
    
    # Expiring components (next 7 days)
    from datetime import datetime, timedelta
    expiring_soon = Component.query.filter(
        Component.expires_on <= datetime.now().date() + timedelta(days=7),
        Component.is_available == True
    ).count()
    
    return render_template('dashboard.html', 
                         donors_count=donors_count,
                         components_available=components_available,
                         pending_requests=pending_requests,
                         hospitals_count=hospitals_count,
                         blood_group_data=blood_group_data,
                         component_data=component_data,
                         recent_donations=recent_donations,
                         recent_requests=recent_requests,
                         expiring_soon=expiring_soon)


@main_bp.route('/donors', methods=['GET', 'POST'])
@login_required
@roles_required('technician', 'admin', 'inventory')
def donors():
    if request.method == 'POST':
        donor = Donor(
            full_name=request.form.get('full_name'),
            blood_group=request.form.get('blood_group'),
            dob=datetime.strptime(request.form.get('dob'), '%Y-%m-%d') if request.form.get('dob') else None,
            phone=request.form.get('phone'),
            email=request.form.get('email')
        )
        db.session.add(donor)
        db.session.commit()
        flash('Donor added', 'success')
        return redirect(url_for('main.donors'))
    donors_list = Donor.query.order_by(Donor.created_at.desc()).all()
    return render_template('donors.html', donors=donors_list)


@main_bp.route('/donations', methods=['GET', 'POST'])
@login_required
@roles_required('technician', 'admin')
def donations():
    if request.method == 'POST':
        donation = Donation(
            donor_id=int(request.form.get('donor_id')),
            collection_date=datetime.strptime(request.form.get('collection_date'), '%Y-%m-%d'),
            volume_ml=int(request.form.get('volume_ml')),
            site=request.form.get('site')
        )
        db.session.add(donation)
        db.session.flush()

        blood_group = request.form.get('blood_group')
        for comp_type in ['RBC', 'Plasma', 'Platelets']:
            expires_on = calculate_expiry(donation.collection_date, comp_type)
            comp = Component(
                donation_id=donation.id,
                type=comp_type,
                blood_group=blood_group,
                expires_on=expires_on,
                storage_location='Main Store'
            )
            db.session.add(comp)
        db.session.commit()
        flash('Donation and components recorded', 'success')
        return redirect(url_for('main.donations'))

    donors_list = Donor.query.all()
    donations_list = Donation.query.order_by(Donation.created_at.desc()).all()
    return render_template('donations.html', donors=donors_list, donations=donations_list)


@main_bp.route('/requests', methods=['GET', 'POST'])
@login_required
@roles_required('hospital', 'admin', 'inventory')
def requests_view():
    if request.method == 'POST':
        req = Request(
            hospital_id=int(request.form.get('hospital_id')),
            blood_group=request.form.get('blood_group'),
            component_type=request.form.get('component_type'),
            quantity_units=int(request.form.get('quantity_units')),
        )
        db.session.add(req)
        db.session.commit()
        flash('Request created', 'success')
        return redirect(url_for('main.requests_view'))

    requests_list = Request.query.order_by(Request.created_at.desc()).all()
    hospitals = Hospital.query.all()
    return render_template('requests.html', requests=requests_list, hospitals=hospitals)


@main_bp.route('/requests/<int:req_id>/fulfill', methods=['POST'])
@login_required
@roles_required('inventory', 'admin')
def fulfill_request(req_id: int):
    req = Request.query.get_or_404(req_id)
    if req.status in ['fulfilled', 'cancelled']:
        flash('Request not eligible for fulfillment', 'warning')
        return redirect(url_for('main.requests_view'))

    needed = req.quantity_units - req.fulfilled_units
    if needed <= 0:
        flash('Request already fulfilled', 'info')
        return redirect(url_for('main.requests_view'))

    # FIFO by expiry for matching components
    matches = (
        Component.query
        .filter_by(type=req.component_type, blood_group=req.blood_group, is_available=True)
        .order_by(Component.expires_on.asc())
        .limit(needed)
        .all()
    )
    if not matches:
        flash('No matching components available', 'danger')
        return redirect(url_for('main.requests_view'))

    issued = 0
    for comp in matches:
        comp.is_available = False
        issue = Issue(request_id=req.id, component_id=comp.id)
        db.session.add(issue)
        issued += 1

    req.fulfilled_units += issued
    if req.fulfilled_units >= req.quantity_units:
        req.status = 'fulfilled'
    else:
        req.status = 'partial'

    db.session.commit()
    flash(f'Issued {issued} unit(s). Request status: {req.status}', 'success')
    return redirect(url_for('main.requests_view'))


@main_bp.route('/hospitals', methods=['GET', 'POST'])
@login_required
@roles_required('admin')
def hospitals():
    if request.method == 'POST':
        hospital = Hospital(
            name=request.form.get('name'),
            city=request.form.get('city'),
            contact_person=request.form.get('contact_person'),
            contact_phone=request.form.get('contact_phone')
        )
        db.session.add(hospital)
        db.session.commit()
        flash('Hospital added', 'success')
        return redirect(url_for('main.hospitals'))
    hospitals_list = Hospital.query.order_by(Hospital.created_at.desc()).all()
    return render_template('hospitals.html', hospitals=hospitals_list)


# Inventory page
@main_bp.route('/inventory')
@login_required
@roles_required('inventory', 'admin', 'technician')
def inventory():
    bg = request.args.get('blood_group')
    ctype = request.args.get('type')
    only_available = request.args.get('available') == '1'

    query = Component.query
    if bg:
        query = query.filter(Component.blood_group == bg)
    if ctype:
        query = query.filter(Component.type == ctype)
    if only_available:
        query = query.filter(Component.is_available.is_(True))
    comps = query.order_by(Component.expires_on.asc()).limit(500).all()
    return render_template('inventory.html', components=comps,
                           filter_bg=bg, filter_type=ctype, only_available=only_available)


# Issues history
@main_bp.route('/issues')
@login_required
@roles_required('inventory', 'admin')
def issues():
    issues_list = (
        db.session.query(Issue)
        .order_by(Issue.created_at.desc())
        .limit(500)
        .all()
    )
    return render_template('issues.html', issues=issues_list)


# CSV exports
@main_bp.route('/reports/export/<string:entity>.csv')
@login_required
@roles_required('admin', 'inventory')
def export_csv(entity: str):
    from io import StringIO
    import csv
    si = StringIO()
    writer = csv.writer(si)

    if entity == 'donors':
        writer.writerow(['id', 'full_name', 'blood_group', 'dob', 'phone', 'email', 'created_at'])
        for d in Donor.query.order_by(Donor.id.asc()).all():
            writer.writerow([d.id, d.full_name, d.blood_group, d.dob, d.phone, d.email, d.created_at])
    elif entity == 'inventory':
        writer.writerow(['id', 'type', 'blood_group', 'expires_on', 'available', 'lot_number', 'storage_location'])
        for c in Component.query.order_by(Component.id.asc()).all():
            writer.writerow([c.id, c.type, c.blood_group, c.expires_on, c.is_available, c.lot_number, c.storage_location])
    elif entity == 'requests':
        writer.writerow(['id', 'hospital', 'blood_group', 'component', 'quantity', 'fulfilled_units', 'status', 'created_at'])
        for r in Request.query.order_by(Request.id.asc()).all():
            writer.writerow([r.id, r.hospital.name if r.hospital else '', r.blood_group, r.component_type, r.quantity_units, r.fulfilled_units, r.status, r.created_at])
    else:
        flash('Unknown export entity', 'danger')
        return redirect(url_for('main.dashboard'))

    output = si.getvalue()
    return Response(output, mimetype='text/csv', headers={'Content-Disposition': f'attachment; filename={entity}.csv'})

