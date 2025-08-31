from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, make_response, send_file, current_app
from flask_login import login_required, current_user
from datetime import datetime, date, timedelta
from models import Driver, User, Vehicle, Duty, DutyLog, Penalty, SalaryStatement, RevenueTarget
from forms import VehicleForm, PenaltyForm, ReportFilterForm
from sqlalchemy import func, and_, extract, or_
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.units import inch
import io
import tempfile
import os
from collections import defaultdict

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
    from app import db
    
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

@admin_bp.route('/reports', methods=['GET', 'POST'])
@login_required
@admin_required
def reports():
    form = ReportFilterForm()
    
    # Populate form choices
    drivers = db.session.query(Driver, User).join(User, Driver.user_id == User.id).filter(Driver.status == 'active').all()
    form.driver_id.choices = [('', 'All Drivers')] + [(str(d.Driver.id), d.User.full_name) for d in drivers]
    
    vehicles = Vehicle.query.all()
    form.vehicle_id.choices = [('', 'All Vehicles')] + [(str(v.id), f"{v.reg_no} - {v.model}") for v in vehicles]
    
    # Set default dates (last 30 days)
    if not form.date_from.data:
        form.date_from.data = date.today() - timedelta(days=30)
    if not form.date_to.data:
        form.date_to.data = date.today()
    
    report_data = None
    
    if form.validate_on_submit():
        if form.export_format.data == 'pdf':
            return generate_pdf_report(form)
        else:
            report_data = generate_report_data(form)
    
    # Default dashboard data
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

def generate_report_data(form):
    """Generate comprehensive report data based on form parameters"""
    date_from = form.date_from.data
    date_to = form.date_to.data
    report_type = form.report_type.data
    driver_id = form.driver_id.data if form.driver_id.data else None
    vehicle_id = form.vehicle_id.data if form.vehicle_id.data else None
    
    # Base query filters
    base_filter = and_(
        func.date(DutyLog.created_at) >= date_from,
        func.date(DutyLog.created_at) <= date_to,
        DutyLog.log_type == 'end'
    )
    
    if driver_id:
        base_filter = and_(base_filter, Duty.driver_id == driver_id)
    if vehicle_id:
        base_filter = and_(base_filter, Duty.vehicle_id == vehicle_id)
    
    report_data = {
        'report_type': report_type,
        'date_range': f"{date_from.strftime('%Y-%m-%d')} to {date_to.strftime('%Y-%m-%d')}",
        'filters': {
            'driver_id': driver_id,
            'vehicle_id': vehicle_id
        }
    }
    
    if report_type == 'revenue_summary':
        report_data.update(generate_revenue_summary(base_filter, date_from, date_to))
    elif report_type == 'driver_performance':
        report_data.update(generate_driver_performance(base_filter, date_from, date_to))
    elif report_type == 'vehicle_utilization':
        report_data.update(generate_vehicle_utilization(base_filter, date_from, date_to))
    elif report_type == 'duty_analysis':
        report_data.update(generate_duty_analysis(base_filter, date_from, date_to))
    elif report_type == 'financial_report':
        report_data.update(generate_financial_report(base_filter, date_from, date_to))
    elif report_type == 'penalties_report':
        report_data.update(generate_penalties_report(date_from, date_to, driver_id))
    
    return report_data

def generate_revenue_summary(base_filter, date_from, date_to):
    """Generate revenue summary report"""
    # Total revenue and statistics
    revenue_stats = db.session.query(
        func.sum(DutyLog.revenue_cash + DutyLog.revenue_qr).label('total_revenue'),
        func.sum(DutyLog.revenue_cash).label('cash_revenue'),
        func.sum(DutyLog.revenue_qr).label('qr_revenue'),
        func.sum(DutyLog.daily_pay).label('total_pay'),
        func.sum(DutyLog.expenses).label('total_expenses'),
        func.count(DutyLog.id).label('total_duties'),
        func.avg(DutyLog.revenue_cash + DutyLog.revenue_qr).label('avg_revenue')
    ).join(Duty, DutyLog.duty_id == Duty.id).filter(base_filter).first()
    
    # Daily revenue breakdown
    daily_breakdown = db.session.query(
        func.date(DutyLog.created_at).label('date'),
        func.sum(DutyLog.revenue_cash + DutyLog.revenue_qr).label('revenue'),
        func.sum(DutyLog.daily_pay).label('pay'),
        func.count(DutyLog.id).label('duties')
    ).join(Duty, DutyLog.duty_id == Duty.id).filter(base_filter).group_by(
        func.date(DutyLog.created_at)
    ).order_by('date').all()
    
    # Revenue targets comparison
    revenue_targets = RevenueTarget.query.filter(
        RevenueTarget.created_at >= date_from,
        RevenueTarget.created_at <= date_to
    ).all()
    
    return {
        'revenue_stats': revenue_stats,
        'daily_breakdown': daily_breakdown,
        'revenue_targets': revenue_targets,
        'profit_margin': ((revenue_stats.total_revenue or 0) - (revenue_stats.total_pay or 0)) if revenue_stats else 0
    }

def generate_driver_performance(base_filter, date_from, date_to):
    """Generate driver performance report"""
    # Driver performance metrics
    driver_stats = db.session.query(
        User.full_name,
        Driver.id.label('driver_id'),
        func.sum(DutyLog.revenue_cash + DutyLog.revenue_qr).label('total_revenue'),
        func.sum(DutyLog.daily_pay).label('total_pay'),
        func.count(DutyLog.id).label('total_duties'),
        func.avg(DutyLog.revenue_cash + DutyLog.revenue_qr).label('avg_revenue'),
        func.sum(DutyLog.expenses).label('total_expenses')
    ).join(
        Driver, User.id == Driver.user_id
    ).join(
        Duty, Driver.id == Duty.driver_id
    ).join(
        DutyLog, Duty.id == DutyLog.duty_id
    ).filter(base_filter).group_by(
        User.id, User.full_name, Driver.id
    ).order_by(func.sum(DutyLog.revenue_cash + DutyLog.revenue_qr).desc()).all()
    
    # Driver penalties in the period
    driver_penalties = db.session.query(
        User.full_name,
        func.sum(Penalty.amount).label('total_penalties'),
        func.count(Penalty.id).label('penalty_count')
    ).join(
        Driver, User.id == Driver.user_id
    ).join(
        Penalty, Driver.id == Penalty.driver_id
    ).filter(
        func.date(Penalty.created_at) >= date_from,
        func.date(Penalty.created_at) <= date_to
    ).group_by(User.id, User.full_name).all()
    
    return {
        'driver_stats': driver_stats,
        'driver_penalties': driver_penalties
    }

def generate_vehicle_utilization(base_filter, date_from, date_to):
    """Generate vehicle utilization report"""
    # Vehicle usage statistics
    vehicle_stats = db.session.query(
        Vehicle.reg_no,
        Vehicle.model,
        Vehicle.id.label('vehicle_id'),
        func.sum(DutyLog.revenue_cash + DutyLog.revenue_qr).label('total_revenue'),
        func.count(DutyLog.id).label('total_duties'),
        func.avg(DutyLog.revenue_cash + DutyLog.revenue_qr).label('avg_revenue')
    ).join(
        Duty, Vehicle.id == Duty.vehicle_id
    ).join(
        DutyLog, Duty.id == DutyLog.duty_id
    ).filter(base_filter).group_by(
        Vehicle.id, Vehicle.reg_no, Vehicle.model
    ).order_by(func.count(DutyLog.id).desc()).all()
    
    # Vehicle maintenance status
    vehicles_maintenance = Vehicle.query.filter_by(status='maintenance').all()
    
    return {
        'vehicle_stats': vehicle_stats,
        'vehicles_maintenance': vehicles_maintenance
    }

def generate_duty_analysis(base_filter, date_from, date_to):
    """Generate duty analysis report"""
    # Duty completion statistics
    duty_stats = db.session.query(
        func.count(Duty.id).label('total_duties'),
        func.sum(func.case([(Duty.status == 'completed', 1)], else_=0)).label('completed_duties'),
        func.sum(func.case([(Duty.status == 'ongoing', 1)], else_=0)).label('ongoing_duties'),
        func.avg(
            func.extract('epoch', DutyLog.created_at) - 
            func.extract('epoch', Duty.start_time)
        ).label('avg_duty_duration')
    ).join(
        DutyLog, Duty.id == DutyLog.duty_id
    ).filter(base_filter).first()
    
    # Monthly duty trends
    monthly_trends = db.session.query(
        func.extract('month', DutyLog.created_at).label('month'),
        func.extract('year', DutyLog.created_at).label('year'),
        func.count(DutyLog.id).label('duties'),
        func.sum(DutyLog.revenue_cash + DutyLog.revenue_qr).label('revenue')
    ).join(Duty, DutyLog.duty_id == Duty.id).filter(base_filter).group_by(
        func.extract('month', DutyLog.created_at),
        func.extract('year', DutyLog.created_at)
    ).order_by('year', 'month').all()
    
    return {
        'duty_stats': duty_stats,
        'monthly_trends': monthly_trends
    }

def generate_financial_report(base_filter, date_from, date_to):
    """Generate comprehensive financial report"""
    # Financial summary
    financial_summary = db.session.query(
        func.sum(DutyLog.revenue_cash + DutyLog.revenue_qr).label('gross_revenue'),
        func.sum(DutyLog.daily_pay).label('driver_payments'),
        func.sum(DutyLog.expenses).label('operational_expenses'),
        func.sum(Penalty.amount).label('penalty_income')
    ).select_from(DutyLog).join(
        Duty, DutyLog.duty_id == Duty.id
    ).outerjoin(
        Penalty, and_(
            Penalty.driver_id == Duty.driver_id,
            func.date(Penalty.created_at) >= date_from,
            func.date(Penalty.created_at) <= date_to
        )
    ).filter(base_filter).first()
    
    # Payment method breakdown
    payment_breakdown = db.session.query(
        func.sum(DutyLog.revenue_cash).label('cash_total'),
        func.sum(DutyLog.revenue_qr).label('digital_total'),
        (func.sum(DutyLog.revenue_cash) / func.sum(DutyLog.revenue_cash + DutyLog.revenue_qr) * 100).label('cash_percentage')
    ).join(Duty, DutyLog.duty_id == Duty.id).filter(base_filter).first()
    
    return {
        'financial_summary': financial_summary,
        'payment_breakdown': payment_breakdown,
        'net_profit': (financial_summary.gross_revenue or 0) - (financial_summary.driver_payments or 0) - (financial_summary.operational_expenses or 0)
    }

def generate_penalties_report(date_from, date_to, driver_id=None):
    """Generate penalties report"""
    query = db.session.query(
        User.full_name,
        Penalty.reason,
        Penalty.amount,
        Penalty.created_at
    ).join(
        Driver, Penalty.driver_id == Driver.id
    ).join(
        User, Driver.user_id == User.id
    ).filter(
        func.date(Penalty.created_at) >= date_from,
        func.date(Penalty.created_at) <= date_to
    )
    
    if driver_id:
        query = query.filter(Driver.id == driver_id)
    
    penalties = query.order_by(Penalty.created_at.desc()).all()
    
    # Penalty summary
    penalty_summary = db.session.query(
        func.sum(Penalty.amount).label('total_amount'),
        func.count(Penalty.id).label('total_penalties'),
        func.avg(Penalty.amount).label('avg_penalty')
    ).filter(
        func.date(Penalty.created_at) >= date_from,
        func.date(Penalty.created_at) <= date_to
    )
    
    if driver_id:
        penalty_summary = penalty_summary.filter(Penalty.driver_id == driver_id)
    
    penalty_summary = penalty_summary.first()
    
    return {
        'penalties': penalties,
        'penalty_summary': penalty_summary
    }

def generate_pdf_report(form):
    """Generate and return PDF report using ReportLab"""
    report_data = generate_report_data(form)
    
    # Create PDF using ReportLab
    pdf_buffer = io.BytesIO()
    doc = SimpleDocTemplate(pdf_buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []
    
    # Header
    header_style = ParagraphStyle(
        'CustomHeader',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.blue,
        alignment=1,  # Center alignment
        spaceAfter=20
    )
    story.append(Paragraph("🚌 PLS TRAVELS", header_style))
    
    # Report title
    title_style = ParagraphStyle(
        'ReportTitle',
        parent=styles['Heading2'],
        fontSize=18,
        alignment=1,
        spaceAfter=10
    )
    report_titles = {
        'revenue_summary': 'Revenue Summary Report',
        'driver_performance': 'Driver Performance Report',
        'vehicle_utilization': 'Vehicle Utilization Report',
        'duty_analysis': 'Duty Analysis Report',
        'financial_report': 'Financial Report',
        'penalties_report': 'Penalties Report'
    }
    story.append(Paragraph(report_titles.get(form.report_type.data, 'Report'), title_style))
    story.append(Paragraph(f"Period: {report_data['date_range']}", styles['Normal']))
    story.append(Spacer(1, 20))
    
    # Add report content based on type
    if form.report_type.data == 'revenue_summary' and 'revenue_stats' in report_data:
        story.extend(create_revenue_summary_pdf(report_data, styles))
    elif form.report_type.data == 'driver_performance' and 'driver_stats' in report_data:
        story.extend(create_driver_performance_pdf(report_data, styles))
    elif form.report_type.data == 'vehicle_utilization' and 'vehicle_stats' in report_data:
        story.extend(create_vehicle_utilization_pdf(report_data, styles))
    elif form.report_type.data == 'financial_report' and 'financial_summary' in report_data:
        story.extend(create_financial_report_pdf(report_data, styles))
    elif form.report_type.data == 'penalties_report' and 'penalties' in report_data:
        story.extend(create_penalties_report_pdf(report_data, styles))
    else:
        story.append(Paragraph("No data available for the selected criteria and date range.", styles['Normal']))
    
    # Footer
    story.append(Spacer(1, 30))
    footer_text = f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | PLS TRAVELS Management System"
    story.append(Paragraph(footer_text, styles['Normal']))
    
    try:
        doc.build(story)
        pdf_buffer.seek(0)
        
        # Create response
        response = make_response(pdf_buffer.getvalue())
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename="{form.report_type.data}_report_{date.today().strftime("%Y%m%d")}.pdf"'
        
        return response
        
    except Exception as e:
        flash(f'Error generating PDF: {str(e)}', 'error')
        return redirect(url_for('admin.reports'))

def create_revenue_summary_pdf(report_data, styles):
    """Create revenue summary section for PDF"""
    content = []
    stats = report_data['revenue_stats']
    
    # Summary table
    content.append(Paragraph("Revenue Summary", styles['Heading3']))
    
    if stats:
        data = [
            ['Metric', 'Value'],
            ['Total Revenue', f"₹{stats.total_revenue or 0:,.2f}"],
            ['Cash Revenue', f"₹{stats.cash_revenue or 0:,.2f}"],
            ['QR Revenue', f"₹{stats.qr_revenue or 0:,.2f}"],
            ['Total Driver Pay', f"₹{stats.total_pay or 0:,.2f}"],
            ['Total Expenses', f"₹{stats.total_expenses or 0:,.2f}"],
            ['Total Duties', f"{stats.total_duties or 0}"],
            ['Average Revenue per Duty', f"₹{stats.avg_revenue or 0:,.2f}"],
            ['Profit Margin', f"₹{report_data.get('profit_margin', 0):,.2f}"]
        ]
        
        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        content.append(table)
    else:
        content.append(Paragraph("No revenue data available for the selected period.", styles['Normal']))
    
    content.append(Spacer(1, 20))
    return content

def create_driver_performance_pdf(report_data, styles):
    """Create driver performance section for PDF"""
    content = []
    content.append(Paragraph("Driver Performance", styles['Heading3']))
    
    if report_data['driver_stats']:
        data = [['Driver Name', 'Revenue', 'Pay', 'Duties', 'Avg Revenue']]
        for driver in report_data['driver_stats'][:10]:  # Top 10
            data.append([
                driver.full_name,
                f"₹{driver.total_revenue or 0:,.2f}",
                f"₹{driver.total_pay or 0:,.2f}",
                str(driver.total_duties or 0),
                f"₹{driver.avg_revenue or 0:,.2f}"
            ])
        
        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        content.append(table)
    else:
        content.append(Paragraph("No driver performance data available.", styles['Normal']))
    
    content.append(Spacer(1, 20))
    return content

def create_vehicle_utilization_pdf(report_data, styles):
    """Create vehicle utilization section for PDF"""
    content = []
    content.append(Paragraph("Vehicle Utilization", styles['Heading3']))
    
    if report_data['vehicle_stats']:
        data = [['Vehicle', 'Model', 'Revenue', 'Duties', 'Avg Revenue']]
        for vehicle in report_data['vehicle_stats']:
            data.append([
                vehicle.reg_no,
                vehicle.model,
                f"₹{vehicle.total_revenue or 0:,.2f}",
                str(vehicle.total_duties or 0),
                f"₹{vehicle.avg_revenue or 0:,.2f}"
            ])
        
        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        content.append(table)
    else:
        content.append(Paragraph("No vehicle utilization data available.", styles['Normal']))
    
    content.append(Spacer(1, 20))
    return content

def create_financial_report_pdf(report_data, styles):
    """Create financial report section for PDF"""
    content = []
    content.append(Paragraph("Financial Summary", styles['Heading3']))
    
    summary = report_data['financial_summary']
    if summary:
        data = [
            ['Financial Metric', 'Amount'],
            ['Gross Revenue', f"₹{summary.gross_revenue or 0:,.2f}"],
            ['Driver Payments', f"₹{summary.driver_payments or 0:,.2f}"],
            ['Operational Expenses', f"₹{summary.operational_expenses or 0:,.2f}"],
            ['Penalty Income', f"₹{summary.penalty_income or 0:,.2f}"],
            ['Net Profit', f"₹{report_data.get('net_profit', 0):,.2f}"]
        ]
        
        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        content.append(table)
    else:
        content.append(Paragraph("No financial data available.", styles['Normal']))
    
    content.append(Spacer(1, 20))
    return content

def create_penalties_report_pdf(report_data, styles):
    """Create penalties report section for PDF"""
    content = []
    content.append(Paragraph("Penalties Report", styles['Heading3']))
    
    summary = report_data['penalty_summary']
    if summary:
        content.append(Paragraph(f"Total Penalties: {summary.total_penalties or 0}", styles['Normal']))
        content.append(Paragraph(f"Total Amount: ₹{summary.total_amount or 0:,.2f}", styles['Normal']))
        content.append(Paragraph(f"Average Penalty: ₹{summary.avg_penalty or 0:,.2f}", styles['Normal']))
        content.append(Spacer(1, 10))
    
    if report_data['penalties']:
        data = [['Driver', 'Reason', 'Amount', 'Date']]
        for penalty in report_data['penalties'][:20]:  # Limit to 20 entries
            data.append([
                penalty.full_name,
                penalty.reason[:30] + '...' if len(penalty.reason) > 30 else penalty.reason,
                f"₹{penalty.amount:,.2f}",
                penalty.created_at.strftime('%Y-%m-%d')
            ])
        
        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        content.append(table)
    else:
        content.append(Paragraph("No penalties found for the selected period.", styles['Normal']))
    
    content.append(Spacer(1, 20))
    return content
