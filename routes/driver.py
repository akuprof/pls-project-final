import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from datetime import datetime, date
from app import db
from models import Driver, Duty, DutyLog, Vehicle, SalaryStatement, RevenueTarget
from forms import DriverProfileForm, StartDutyForm, EndDutyForm
from sqlalchemy import func, and_, extract

driver_bp = Blueprint('driver', __name__)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'pdf'}

def save_file(file, prefix=''):
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{prefix}_{timestamp}_{filename}"
        file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        return filename
    return None

def calculate_daily_pay(total_revenue):
    """Calculate driver's daily pay based on revenue target system"""
    target = RevenueTarget.query.first()
    if not target:
        # Default values if no target is set
        daily_target = 2250
        share_below = 30
        share_above = 70
    else:
        daily_target = target.daily_target
        share_below = target.share_below_target
        share_above = target.share_above_target
    
    if total_revenue <= daily_target:
        return total_revenue * (share_below / 100)
    else:
        base_pay = daily_target * (share_below / 100)
        surplus = total_revenue - daily_target
        surplus_pay = surplus * (share_above / 100)
        return base_pay + surplus_pay

@driver_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'driver':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    driver = Driver.query.filter_by(user_id=current_user.id).first()
    if not driver:
        flash('Please complete your profile first', 'warning')
        return redirect(url_for('driver.profile'))
    
    # Get current ongoing duty
    ongoing_duty = Duty.query.filter_by(driver_id=driver.id, status='ongoing').first()
    
    # Get recent duties (last 5)
    recent_duties = Duty.query.filter_by(driver_id=driver.id).order_by(Duty.created_at.desc()).limit(5).all()
    
    # Calculate today's earnings
    today = date.today()
    today_earnings = db.session.query(func.sum(DutyLog.daily_pay)).filter(
        and_(
            DutyLog.duty_id.in_(
                db.session.query(Duty.id).filter_by(driver_id=driver.id)
            ),
            func.date(DutyLog.created_at) == today,
            DutyLog.log_type == 'end'
        )
    ).scalar() or 0
    
    return render_template('driver/dashboard.html', 
                         driver=driver, 
                         ongoing_duty=ongoing_duty,
                         recent_duties=recent_duties,
                         today_earnings=today_earnings)

@driver_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if current_user.role != 'driver':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    driver = Driver.query.filter_by(user_id=current_user.id).first()
    form = DriverProfileForm()
    
    if form.validate_on_submit():
        if not driver:
            driver = Driver(user_id=current_user.id)
            db.session.add(driver)
        
        driver.address = form.address.data
        driver.bank_details = form.bank_details.data
        
        # Handle file uploads
        if form.aadhar.data:
            aadhar_filename = save_file(form.aadhar.data, 'aadhar')
            if aadhar_filename:
                driver.aadhar_url = aadhar_filename
        
        if form.license.data:
            license_filename = save_file(form.license.data, 'license')
            if license_filename:
                driver.license_url = license_filename
        
        if form.selfie.data:
            selfie_filename = save_file(form.selfie.data, 'selfie')
            if selfie_filename:
                driver.selfie_url = selfie_filename
        
        driver.status = 'pending'
        db.session.commit()
        flash('Profile updated successfully! Waiting for admin approval.', 'success')
        return redirect(url_for('driver.dashboard'))
    
    return render_template('driver/profile.html', form=form, driver=driver)

@driver_bp.route('/start_duty', methods=['GET', 'POST'])
@login_required
def start_duty():
    if current_user.role != 'driver':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    driver = Driver.query.filter_by(user_id=current_user.id).first()
    if not driver or driver.status != 'active':
        flash('Your profile is not approved yet', 'error')
        return redirect(url_for('driver.dashboard'))
    
    # Check if driver already has ongoing duty
    ongoing_duty = Duty.query.filter_by(driver_id=driver.id, status='ongoing').first()
    if ongoing_duty:
        flash('You already have an ongoing duty', 'warning')
        return redirect(url_for('driver.dashboard'))
    
    # Get available vehicles
    available_vehicles = Vehicle.query.filter_by(status='available').all()
    if not available_vehicles:
        flash('No vehicles available for assignment', 'error')
        return redirect(url_for('driver.dashboard'))
    
    form = StartDutyForm()
    # Populate vehicle choices dynamically
    form.vehicle_id.choices = [(str(v.id), f"{v.reg_no} - {v.model}") for v in available_vehicles]
    
    if form.validate_on_submit():
        # Get the selected vehicle
        selected_vehicle_id = int(form.vehicle_id.data)
        vehicle = Vehicle.query.get(selected_vehicle_id)
        
        # Verify the vehicle is still available
        if not vehicle or vehicle.status != 'available':
            flash('Selected vehicle is no longer available. Please choose another.', 'error')
            return redirect(url_for('driver.start_duty'))
        
        vehicle.status = 'assigned'
        
        # Create new duty
        duty = Duty(
            driver_id=driver.id,
            vehicle_id=vehicle.id,
            start_time=datetime.utcnow(),
            status='ongoing'
        )
        db.session.add(duty)
        db.session.flush()  # Get duty ID
        
        # Create start duty log
        start_log = DutyLog(
            duty_id=duty.id,
            log_type='start',
            fuel_level=form.fuel_level.data,
            odometer=form.odometer.data,
            remarks=form.remarks.data
        )
        
        # Handle file uploads
        if form.fuel_photo.data:
            start_log.fuel_photo = save_file(form.fuel_photo.data, 'fuel_start')
        
        if form.odometer_photo.data:
            start_log.odometer_photo = save_file(form.odometer_photo.data, 'odometer_start')
        
        if form.vehicle_photo.data:
            start_log.vehicle_photo = save_file(form.vehicle_photo.data, 'vehicle_start')
        
        db.session.add(start_log)
        db.session.commit()
        
        flash(f'Duty started successfully with vehicle {vehicle.reg_no}!', 'success')
        return redirect(url_for('driver.dashboard'))
    
    return render_template('driver/start_duty.html', form=form, available_vehicles=available_vehicles)

@driver_bp.route('/end_duty', methods=['GET', 'POST'])
@login_required
def end_duty():
    if current_user.role != 'driver':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    driver = Driver.query.filter_by(user_id=current_user.id).first()
    ongoing_duty = Duty.query.filter_by(driver_id=driver.id, status='ongoing').first()
    
    if not ongoing_duty:
        flash('No ongoing duty found', 'error')
        return redirect(url_for('driver.dashboard'))
    
    form = EndDutyForm()
    
    if form.validate_on_submit():
        # Calculate total revenue and daily pay
        total_revenue = form.revenue_cash.data + form.revenue_qr.data
        daily_pay = calculate_daily_pay(total_revenue)
        
        # Create end duty log
        end_log = DutyLog(
            duty_id=ongoing_duty.id,
            log_type='end',
            fuel_level=form.fuel_level.data,
            odometer=form.odometer.data,
            revenue_cash=form.revenue_cash.data,
            revenue_qr=form.revenue_qr.data,
            expenses=form.expenses.data,
            car_condition=form.car_condition.data,
            damage_report=form.damage_report.data,
            remarks=form.remarks.data,
            daily_pay=daily_pay
        )
        
        # Handle file uploads
        if form.fuel_photo.data:
            end_log.fuel_photo = save_file(form.fuel_photo.data, 'fuel_end')
        
        if form.odometer_photo.data:
            end_log.odometer_photo = save_file(form.odometer_photo.data, 'odometer_end')
        
        if form.expense_photo.data:
            end_log.expense_photo = save_file(form.expense_photo.data, 'expense')
        
        if form.damage_photo.data and form.damage_report.data:
            end_log.damage_photo = save_file(form.damage_photo.data, 'damage')
        
        # Update duty status
        ongoing_duty.end_time = datetime.utcnow()
        ongoing_duty.status = 'completed'
        
        # Free up the vehicle
        ongoing_duty.vehicle.status = 'available'
        
        db.session.add(end_log)
        db.session.commit()
        
        flash(f'Duty completed successfully! Daily pay: ₹{daily_pay:.2f}', 'success')
        return redirect(url_for('driver.dashboard'))
    
    return render_template('driver/end_duty.html', form=form, ongoing_duty=ongoing_duty)

@driver_bp.route('/earnings')
@login_required
def earnings():
    if current_user.role != 'driver':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    driver = Driver.query.filter_by(user_id=current_user.id).first()
    if not driver:
        return redirect(url_for('driver.profile'))
    
    # Get current month earnings
    current_month = datetime.now().month
    current_year = datetime.now().year
    
    monthly_earnings = db.session.query(func.sum(DutyLog.daily_pay)).filter(
        and_(
            DutyLog.duty_id.in_(
                db.session.query(Duty.id).filter_by(driver_id=driver.id)
            ),
            extract('month', DutyLog.created_at) == current_month,
            extract('year', DutyLog.created_at) == current_year,
            DutyLog.log_type == 'end'
        )
    ).scalar() or 0
    
    # Get daily earnings for current month
    daily_earnings = db.session.query(
        func.date(DutyLog.created_at).label('date'),
        func.sum(DutyLog.daily_pay).label('earnings')
    ).filter(
        and_(
            DutyLog.duty_id.in_(
                db.session.query(Duty.id).filter_by(driver_id=driver.id)
            ),
            extract('month', DutyLog.created_at) == current_month,
            extract('year', DutyLog.created_at) == current_year,
            DutyLog.log_type == 'end'
        )
    ).group_by(func.date(DutyLog.created_at)).all()
    
    # Get salary statements
    salary_statements = SalaryStatement.query.filter_by(driver_id=driver.id).order_by(
        SalaryStatement.month_year.desc()
    ).all()
    
    return render_template('driver/earnings.html', 
                         monthly_earnings=monthly_earnings,
                         daily_earnings=daily_earnings,
                         salary_statements=salary_statements)

@driver_bp.route('/duties')
@login_required
def duties():
    if current_user.role != 'driver':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    driver = Driver.query.filter_by(user_id=current_user.id).first()
    if not driver:
        flash('Please complete your profile first', 'warning')
        return redirect(url_for('driver.profile'))
    
    # Get all duties for this driver with pagination
    page = request.args.get('page', 1, type=int)
    duties = Duty.query.filter_by(driver_id=driver.id).order_by(
        Duty.created_at.desc()
    ).paginate(page=page, per_page=10, error_out=False)
    
    return render_template('driver/duties.html', duties=duties)
