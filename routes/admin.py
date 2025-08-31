from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from datetime import datetime, date
from app import db
from models import Driver, User, Vehicle, Duty, DutyLog, Penalty, SalaryStatement, RevenueTarget
from forms import VehicleForm, PenaltyForm
from sqlalchemy import func, and_, extract

admin_bp = Blueprint('admin', __name__)

def admin_required(f):
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    # Get statistics
    total_drivers = Driver.query.count()
    active_drivers = Driver.query.filter_by(status='active').count()
    pending_drivers = Driver.query.filter_by(status='pending').count()
    total_vehicles = Vehicle.query.count()
    available_vehicles = Vehicle.query.filter_by(status='available').count()
    ongoing_duties = Duty.query.filter_by(status='ongoing').count()
    
    # Get today's earnings
    today = date.today()
    today_revenue = db.session.query(
        func.sum(DutyLog.revenue_cash + DutyLog.revenue_qr)
    ).filter(
        and_(
            func.date(DutyLog.created_at) == today,
            DutyLog.log_type == 'end'
        )
    ).scalar() or 0
    
    # Get recent activities (last 10 duties)
    recent_duties = db.session.query(Duty, Driver, User, Vehicle).join(
        Driver, Duty.driver_id == Driver.id
    ).join(
        User, Driver.user_id == User.id
    ).join(
        Vehicle, Duty.vehicle_id == Vehicle.id
    ).order_by(Duty.created_at.desc()).limit(10).all()
    
    return render_template('admin/dashboard.html',
                         total_drivers=total_drivers,
                         active_drivers=active_drivers,
                         pending_drivers=pending_drivers,
                         total_vehicles=total_vehicles,
                         available_vehicles=available_vehicles,
                         ongoing_duties=ongoing_duties,
                         today_revenue=today_revenue,
                         recent_duties=recent_duties)

@admin_bp.route('/drivers')
@login_required
@admin_required
def drivers():
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', 'all')
    
    query = db.session.query(Driver, User).join(User, Driver.user_id == User.id)
    
    if status_filter != 'all':
        query = query.filter(Driver.status == status_filter)
    
    drivers = query.order_by(Driver.created_at.desc()).paginate(
        page=page, per_page=10, error_out=False
    )
    
    return render_template('admin/drivers.html', drivers=drivers, status_filter=status_filter)

@admin_bp.route('/drivers/<int:driver_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_driver(driver_id):
    driver = Driver.query.get_or_404(driver_id)
    driver.status = 'active'
    db.session.commit()
    flash(f'Driver {driver.user.full_name} approved successfully', 'success')
    return redirect(url_for('admin.drivers'))

@admin_bp.route('/drivers/<int:driver_id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_driver(driver_id):
    driver = Driver.query.get_or_404(driver_id)
    driver.status = 'rejected'
    db.session.commit()
    flash(f'Driver {driver.user.full_name} rejected', 'warning')
    return redirect(url_for('admin.drivers'))

@admin_bp.route('/drivers/<int:driver_id>/terminate', methods=['POST'])
@login_required
@admin_required
def terminate_driver(driver_id):
    driver = Driver.query.get_or_404(driver_id)
    driver.status = 'terminated'
    
    # End any ongoing duties
    ongoing_duties = Duty.query.filter_by(driver_id=driver_id, status='ongoing').all()
    for duty in ongoing_duties:
        duty.status = 'completed'
        duty.end_time = datetime.utcnow()
        if duty.vehicle:
            duty.vehicle.status = 'available'
    
    db.session.commit()
    flash(f'Driver {driver.user.full_name} terminated', 'info')
    return redirect(url_for('admin.drivers'))

@admin_bp.route('/vehicles', methods=['GET', 'POST'])
@login_required
@admin_required
def vehicles():
    form = VehicleForm()
    
    if form.validate_on_submit():
        # Check if registration number already exists
        existing_vehicle = Vehicle.query.filter_by(reg_no=form.reg_no.data).first()
        if existing_vehicle:
            flash('Vehicle with this registration number already exists', 'error')
        else:
            vehicle = Vehicle(
                reg_no=form.reg_no.data,
                model=form.model.data,
                insurance_expiry=form.insurance_expiry.data,
                fitness_expiry=form.fitness_expiry.data,
                status=form.status.data
            )
            db.session.add(vehicle)
            db.session.commit()
            flash('Vehicle added successfully', 'success')
            return redirect(url_for('admin.vehicles'))
    
    vehicles = Vehicle.query.order_by(Vehicle.created_at.desc()).all()
    return render_template('admin/vehicles.html', vehicles=vehicles, form=form)

@admin_bp.route('/vehicles/<int:vehicle_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_vehicle(vehicle_id):
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    
    # Check if vehicle is currently assigned
    ongoing_duty = Duty.query.filter_by(vehicle_id=vehicle_id, status='ongoing').first()
    if ongoing_duty:
        flash('Cannot delete vehicle that is currently assigned to a duty', 'error')
    else:
        db.session.delete(vehicle)
        db.session.commit()
        flash('Vehicle deleted successfully', 'success')
    
    return redirect(url_for('admin.vehicles'))

@admin_bp.route('/duties')
@login_required
@admin_required
def duties():
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', 'all')
    
    query = db.session.query(Duty, Driver, User, Vehicle).join(
        Driver, Duty.driver_id == Driver.id
    ).join(
        User, Driver.user_id == User.id
    ).join(
        Vehicle, Duty.vehicle_id == Vehicle.id
    )
    
    if status_filter != 'all':
        query = query.filter(Duty.status == status_filter)
    
    duties = query.order_by(Duty.created_at.desc()).paginate(
        page=page, per_page=15, error_out=False
    )
    
    return render_template('admin/duties.html', duties=duties, status_filter=status_filter)

@admin_bp.route('/duties/<int:duty_id>')
@login_required
@admin_required
def duty_detail(duty_id):
    duty = db.session.query(Duty, Driver, User, Vehicle).join(
        Driver, Duty.driver_id == Driver.id
    ).join(
        User, Driver.user_id == User.id
    ).join(
        Vehicle, Duty.vehicle_id == Vehicle.id
    ).filter(Duty.id == duty_id).first_or_404()
    
    duty_logs = DutyLog.query.filter_by(duty_id=duty_id).order_by(DutyLog.created_at).all()
    
    return render_template('admin/duty_detail.html', duty=duty, duty_logs=duty_logs)

@admin_bp.route('/reports')
@login_required
@admin_required
def reports():
    # Get monthly revenue summary
    current_month = datetime.now().month
    current_year = datetime.now().year
    
    monthly_revenue = db.session.query(
        func.sum(DutyLog.revenue_cash + DutyLog.revenue_qr).label('total_revenue'),
        func.sum(DutyLog.daily_pay).label('total_pay'),
        func.count(DutyLog.id).label('total_duties')
    ).filter(
        and_(
            extract('month', DutyLog.created_at) == current_month,
            extract('year', DutyLog.created_at) == current_year,
            DutyLog.log_type == 'end'
        )
    ).first()
    
    # Get daily revenue for current month
    daily_revenues = db.session.query(
        func.date(DutyLog.created_at).label('date'),
        func.sum(DutyLog.revenue_cash + DutyLog.revenue_qr).label('revenue'),
        func.sum(DutyLog.daily_pay).label('pay'),
        func.count(DutyLog.id).label('duties')
    ).filter(
        and_(
            extract('month', DutyLog.created_at) == current_month,
            extract('year', DutyLog.created_at) == current_year,
            DutyLog.log_type == 'end'
        )
    ).group_by(func.date(DutyLog.created_at)).order_by('date').all()
    
    # Get top performing drivers
    top_drivers = db.session.query(
        User.full_name,
        func.sum(DutyLog.revenue_cash + DutyLog.revenue_qr).label('total_revenue'),
        func.sum(DutyLog.daily_pay).label('total_pay'),
        func.count(DutyLog.id).label('total_duties')
    ).join(
        Driver, User.id == Driver.user_id
    ).join(
        Duty, Driver.id == Duty.driver_id
    ).join(
        DutyLog, and_(Duty.id == DutyLog.duty_id, DutyLog.log_type == 'end')
    ).filter(
        and_(
            extract('month', DutyLog.created_at) == current_month,
            extract('year', DutyLog.created_at) == current_year
        )
    ).group_by(User.id, User.full_name).order_by(func.sum(DutyLog.revenue_cash + DutyLog.revenue_qr).desc()).limit(10).all()
    
    return render_template('admin/reports.html',
                         monthly_revenue=monthly_revenue,
                         daily_revenues=daily_revenues,
                         top_drivers=top_drivers)

@admin_bp.route('/penalties')
@login_required
@admin_required
def penalties():
    penalties = db.session.query(Penalty, Driver, User).join(
        Driver, Penalty.driver_id == Driver.id
    ).join(
        User, Driver.user_id == User.id
    ).order_by(Penalty.created_at.desc()).all()
    
    return render_template('admin/penalties.html', penalties=penalties)

@admin_bp.route('/penalties/add/<int:driver_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def add_penalty(driver_id):
    driver = db.session.query(Driver, User).join(
        User, Driver.user_id == User.id
    ).filter(Driver.id == driver_id).first_or_404()
    
    form = PenaltyForm()
    
    if form.validate_on_submit():
        penalty = Penalty(
            driver_id=driver_id,
            reason=form.reason.data,
            amount=form.amount.data
        )
        db.session.add(penalty)
        db.session.commit()
        flash(f'Penalty added for {driver.User.full_name}', 'success')
        return redirect(url_for('admin.penalties'))
    
    return render_template('admin/add_penalty.html', form=form, driver=driver)
