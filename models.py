from app import db
from flask_login import UserMixin
from datetime import datetime
from sqlalchemy import func

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), unique=True, nullable=False)
    role = db.Column(db.String(20), nullable=False, default='driver')  # 'driver' or 'admin'
    password_hash = db.Column(db.String(256))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship to driver profile
    driver_profile = db.relationship('Driver', backref='user', uselist=False, cascade='all, delete-orphan')

class Driver(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    address = db.Column(db.Text)
    aadhar_url = db.Column(db.String(255))
    license_url = db.Column(db.String(255))
    selfie_url = db.Column(db.String(255))
    bank_details = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')  # 'pending', 'active', 'rejected', 'terminated'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    duties = db.relationship('Duty', backref='driver', cascade='all, delete-orphan')
    penalties = db.relationship('Penalty', backref='driver', cascade='all, delete-orphan')
    salary_statements = db.relationship('SalaryStatement', backref='driver', cascade='all, delete-orphan')

class Vehicle(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reg_no = db.Column(db.String(20), unique=True, nullable=False)
    model = db.Column(db.String(50), nullable=False)
    insurance_expiry = db.Column(db.Date)
    fitness_expiry = db.Column(db.Date)
    status = db.Column(db.String(20), default='available')  # 'available', 'assigned', 'maintenance'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    duties = db.relationship('Duty', backref='vehicle')

class Duty(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    driver_id = db.Column(db.Integer, db.ForeignKey('driver.id'), nullable=False)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicle.id'), nullable=False)
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='ongoing')  # 'ongoing', 'completed'
    audit_status = db.Column(db.String(20), default='pending')  # 'pending', 'approved', 'rejected'
    audit_notes = db.Column(db.Text)
    audited_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    audited_at = db.Column(db.DateTime)
    final_pay = db.Column(db.Float)  # Admin approved final pay amount
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    duty_logs = db.relationship('DutyLog', backref='duty', cascade='all, delete-orphan')
    penalties = db.relationship('Penalty', backref='duty')

class DutyLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    duty_id = db.Column(db.Integer, db.ForeignKey('duty.id'), nullable=False)
    log_type = db.Column(db.String(10), nullable=False)  # 'start' or 'end'
    fuel_level = db.Column(db.String(20))
    fuel_photo = db.Column(db.String(255))
    odometer = db.Column(db.Integer)
    odometer_photo = db.Column(db.String(255))
    vehicle_photo = db.Column(db.String(255))
    revenue_cash = db.Column(db.Float, default=0)
    revenue_qr = db.Column(db.Float, default=0)
    expenses = db.Column(db.Float, default=0)
    expense_photo = db.Column(db.String(255))
    car_condition = db.Column(db.String(20))  # 'clean' or 'dirty'
    damage_report = db.Column(db.Boolean, default=False)
    damage_photo = db.Column(db.String(255))
    remarks = db.Column(db.Text)
    daily_pay = db.Column(db.Float, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Penalty(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    driver_id = db.Column(db.Integer, db.ForeignKey('driver.id'), nullable=False)
    duty_id = db.Column(db.Integer, db.ForeignKey('duty.id'))
    reason = db.Column(db.String(255), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class SalaryStatement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    driver_id = db.Column(db.Integer, db.ForeignKey('driver.id'), nullable=False)
    month_year = db.Column(db.String(10), nullable=False)  # 'YYYY-MM'
    total_earnings = db.Column(db.Float, default=0)
    penalties_deductions = db.Column(db.Float, default=0)
    net_salary = db.Column(db.Float, default=0)
    generated_at = db.Column(db.DateTime, default=datetime.utcnow)

class RevenueTarget(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    daily_target = db.Column(db.Float, default=2250)
    share_below_target = db.Column(db.Float, default=30)  # Percentage
    share_above_target = db.Column(db.Float, default=70)  # Percentage
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
