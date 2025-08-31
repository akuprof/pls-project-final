from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import StringField, PasswordField, TextAreaField, SelectField, IntegerField, FloatField, BooleanField, DateField
from wtforms.validators import DataRequired, Length, NumberRange, Optional
from wtforms.widgets import TextArea

class LoginForm(FlaskForm):
    phone = StringField('Phone Number', validators=[DataRequired(), Length(min=3, max=15)])
    password = PasswordField('Password', validators=[DataRequired()])

class RegistrationForm(FlaskForm):
    full_name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=100)])
    phone = StringField('Phone Number', validators=[DataRequired(), Length(min=10, max=15)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])

class DriverProfileForm(FlaskForm):
    address = TextAreaField('Address', validators=[DataRequired()], widget=TextArea())
    aadhar = FileField('Aadhar Card', validators=[FileRequired(), FileAllowed(['jpg', 'jpeg', 'png', 'pdf'], 'Images and PDFs only!')])
    license = FileField('Driving License', validators=[FileRequired(), FileAllowed(['jpg', 'jpeg', 'png', 'pdf'], 'Images and PDFs only!')])
    selfie = FileField('Selfie Photo', validators=[FileRequired(), FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')])
    bank_details = TextAreaField('Bank Details', validators=[DataRequired()], widget=TextArea())

class StartDutyForm(FlaskForm):
    vehicle_id = SelectField('Select Vehicle', choices=[], validators=[DataRequired()])
    fuel_level = SelectField('Fuel Level', choices=[
        ('full', 'Full'),
        ('3/4', '3/4 Full'),
        ('1/2', '1/2 Full'),
        ('1/4', '1/4 Full'),
        ('empty', 'Empty')
    ], validators=[DataRequired()])
    fuel_photo = FileField('Fuel Photo', validators=[FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')])
    odometer = IntegerField('Odometer Reading', validators=[DataRequired(), NumberRange(min=0)])
    odometer_photo = FileField('Odometer Photo', validators=[FileRequired(), FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')])
    vehicle_photo = FileField('Vehicle Photo', validators=[FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')])
    remarks = TextAreaField('Remarks', validators=[Optional()], widget=TextArea())

class EndDutyForm(FlaskForm):
    fuel_level = SelectField('Fuel Level', choices=[
        ('full', 'Full'),
        ('3/4', '3/4 Full'),
        ('1/2', '1/2 Full'),
        ('1/4', '1/4 Full'),
        ('empty', 'Empty')
    ], validators=[DataRequired()])
    fuel_photo = FileField('Fuel Photo', validators=[FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')])
    odometer = IntegerField('Odometer Reading', validators=[DataRequired(), NumberRange(min=0)])
    odometer_photo = FileField('Odometer Photo', validators=[FileRequired(), FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')])
    revenue_cash = FloatField('Cash Revenue', validators=[DataRequired(), NumberRange(min=0)], default=0)
    revenue_qr = FloatField('QR Payment Revenue', validators=[DataRequired(), NumberRange(min=0)], default=0)
    expenses = FloatField('Expenses', validators=[DataRequired(), NumberRange(min=0)], default=0)
    expense_photo = FileField('Expense Proof Photo', validators=[FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')])
    car_condition = SelectField('Car Condition', choices=[('clean', 'Clean'), ('dirty', 'Dirty')], validators=[DataRequired()])
    damage_report = BooleanField('Any Damage?')
    damage_photo = FileField('Damage Photo', validators=[FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')])
    remarks = TextAreaField('Remarks', validators=[Optional()], widget=TextArea())

class VehicleForm(FlaskForm):
    reg_no = StringField('Registration Number', validators=[DataRequired(), Length(max=20)])
    model = StringField('Vehicle Model', validators=[DataRequired(), Length(max=50)])
    insurance_expiry = DateField('Insurance Expiry', validators=[Optional()])
    fitness_expiry = DateField('Fitness Expiry', validators=[Optional()])
    status = SelectField('Status', choices=[
        ('available', 'Available'),
        ('assigned', 'Assigned'),
        ('maintenance', 'Under Maintenance')
    ], validators=[DataRequired()])

class PenaltyForm(FlaskForm):
    reason = StringField('Reason', validators=[DataRequired(), Length(max=255)])
    amount = FloatField('Amount', validators=[DataRequired(), NumberRange(min=0)])

class ReportFilterForm(FlaskForm):
    report_type = SelectField('Report Type', choices=[
        ('revenue_summary', 'Revenue Summary'),
        ('driver_performance', 'Driver Performance'),
        ('vehicle_utilization', 'Vehicle Utilization'),
        ('duty_analysis', 'Duty Analysis'),
        ('financial_report', 'Financial Report'),
        ('penalties_report', 'Penalties Report')
    ], validators=[DataRequired()])
    
    date_from = DateField('From Date', validators=[DataRequired()])
    date_to = DateField('To Date', validators=[DataRequired()])
    
    driver_id = SelectField('Driver (Optional)', choices=[('', 'All Drivers')], validators=[Optional()])
    vehicle_id = SelectField('Vehicle (Optional)', choices=[('', 'All Vehicles')], validators=[Optional()])
    
    export_format = SelectField('Export Format', choices=[
        ('view', 'View Online'),
        ('pdf', 'Download PDF')
    ], validators=[DataRequired()], default='view')
    
    include_charts = BooleanField('Include Charts in PDF', default=True)
