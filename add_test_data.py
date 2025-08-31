
from app import app, db
from models import User, Driver, Vehicle, Duty, DutyLog, Penalty, SalaryStatement, RevenueTarget
from werkzeug.security import generate_password_hash
from datetime import datetime, date, timedelta
import random

def add_test_data():
    with app.app_context():
        # Clear existing data (optional - remove if you want to keep existing data)
        # db.drop_all()
        # db.create_all()
        
        # Create admin user if not exists
        admin_user = User.query.filter_by(phone='admin').first()
        if not admin_user:
            admin_user = User(
                full_name='System Administrator',
                phone='admin',
                role='admin',
                password_hash=generate_password_hash('admin123')
            )
            db.session.add(admin_user)
        
        # Create test drivers
        test_drivers_data = [
            {
                'full_name': 'Rajesh Kumar',
                'phone': '9876543210',
                'password': 'driver123',
                'address': '123 MG Road, Bangalore, Karnataka',
                'bank_details': 'SBI Account: 123456789, IFSC: SBIN0001234',
                'status': 'active'
            },
            {
                'full_name': 'Suresh Patel',
                'phone': '9876543211',
                'password': 'driver123',
                'address': '456 FC Road, Pune, Maharashtra',
                'bank_details': 'HDFC Account: 987654321, IFSC: HDFC0001234',
                'status': 'active'
            },
            {
                'full_name': 'Mahesh Singh',
                'phone': '9876543212',
                'password': 'driver123',
                'address': '789 Park Street, Kolkata, West Bengal',
                'bank_details': 'ICICI Account: 456789123, IFSC: ICIC0001234',
                'status': 'pending'
            },
            {
                'full_name': 'Ramesh Sharma',
                'phone': '9876543213',
                'password': 'driver123',
                'address': '321 CP, New Delhi',
                'bank_details': 'Axis Account: 789123456, IFSC: UTIB0001234',
                'status': 'active'
            },
            {
                'full_name': 'Ganesh Rao',
                'phone': '9876543214',
                'password': 'driver123',
                'address': '654 Beach Road, Chennai, Tamil Nadu',
                'bank_details': 'PNB Account: 147258369, IFSC: PUNB0001234',
                'status': 'rejected'
            }
        ]
        
        for driver_data in test_drivers_data:
            # Check if user already exists
            existing_user = User.query.filter_by(phone=driver_data['phone']).first()
            if not existing_user:
                # Create user
                user = User(
                    full_name=driver_data['full_name'],
                    phone=driver_data['phone'],
                    role='driver',
                    password_hash=generate_password_hash(driver_data['password'])
                )
                db.session.add(user)
                db.session.flush()
                
                # Create driver profile
                driver = Driver(
                    user_id=user.id,
                    address=driver_data['address'],
                    bank_details=driver_data['bank_details'],
                    status=driver_data['status'],
                    aadhar_url='test_aadhar.jpg',
                    license_url='test_license.jpg',
                    selfie_url='test_selfie.jpg'
                )
                db.session.add(driver)
        
        # Create test vehicles
        test_vehicles = [
            {'reg_no': 'KA01AB1234', 'model': 'Maruti Swift', 'status': 'available'},
            {'reg_no': 'MH02CD5678', 'model': 'Hyundai i20', 'status': 'assigned'},
            {'reg_no': 'WB03EF9012', 'model': 'Tata Nexon', 'status': 'available'},
            {'reg_no': 'DL04GH3456', 'model': 'Honda City', 'status': 'maintenance'},
            {'reg_no': 'TN05IJ7890', 'model': 'Toyota Innova', 'status': 'available'},
            {'reg_no': 'GJ06KL2345', 'model': 'Maruti Baleno', 'status': 'available'},
            {'reg_no': 'RJ07MN6789', 'model': 'Hyundai Creta', 'status': 'available'}
        ]
        
        for vehicle_data in test_vehicles:
            existing_vehicle = Vehicle.query.filter_by(reg_no=vehicle_data['reg_no']).first()
            if not existing_vehicle:
                vehicle = Vehicle(
                    reg_no=vehicle_data['reg_no'],
                    model=vehicle_data['model'],
                    status=vehicle_data['status'],
                    insurance_expiry=date.today() + timedelta(days=random.randint(30, 365)),
                    fitness_expiry=date.today() + timedelta(days=random.randint(30, 180))
                )
                db.session.add(vehicle)
        
        db.session.commit()
        
        # Get active drivers and available vehicles for duties
        active_drivers = Driver.query.filter_by(status='active').all()
        vehicles = Vehicle.query.all()
        
        # Create test duties and logs
        for i in range(10):
            if active_drivers and vehicles:
                driver = random.choice(active_drivers)
                vehicle = random.choice([v for v in vehicles if v.status in ['available', 'assigned']])
                
                # Create duty from past days
                start_date = datetime.now() - timedelta(days=random.randint(1, 30))
                end_date = start_date + timedelta(hours=random.randint(8, 12))
                
                duty = Duty(
                    driver_id=driver.id,
                    vehicle_id=vehicle.id,
                    start_time=start_date,
                    end_time=end_date,
                    status='completed'
                )
                db.session.add(duty)
                db.session.flush()
                
                # Create start duty log
                start_log = DutyLog(
                    duty_id=duty.id,
                    log_type='start',
                    fuel_level=random.choice(['full', '3/4', '1/2']),
                    odometer=random.randint(50000, 150000),
                    car_condition='clean',
                    remarks='Vehicle checked and ready for duty',
                    created_at=start_date
                )
                db.session.add(start_log)
                
                # Create end duty log
                revenue_cash = random.randint(1500, 4000)
                revenue_qr = random.randint(500, 2000)
                total_revenue = revenue_cash + revenue_qr
                expenses = random.randint(200, 800)
                
                # Calculate daily pay using the same logic as in the app
                target = RevenueTarget.query.first()
                if not target:
                    daily_target = 2250
                    share_below = 30
                    share_above = 70
                else:
                    daily_target = target.daily_target
                    share_below = target.share_below_target
                    share_above = target.share_above_target
                
                if total_revenue <= daily_target:
                    daily_pay = total_revenue * (share_below / 100)
                else:
                    base_pay = daily_target * (share_below / 100)
                    surplus = total_revenue - daily_target
                    surplus_pay = surplus * (share_above / 100)
                    daily_pay = base_pay + surplus_pay
                
                end_log = DutyLog(
                    duty_id=duty.id,
                    log_type='end',
                    fuel_level=random.choice(['1/2', '1/4', 'empty']),
                    odometer=start_log.odometer + random.randint(150, 400),
                    revenue_cash=revenue_cash,
                    revenue_qr=revenue_qr,
                    expenses=expenses,
                    car_condition=random.choice(['clean', 'dirty']),
                    damage_report=random.choice([True, False]) if random.random() < 0.1 else False,
                    remarks='Duty completed successfully',
                    daily_pay=daily_pay,
                    created_at=end_date
                )
                db.session.add(end_log)
        
        # Create one ongoing duty
        if active_drivers and vehicles:
            available_vehicles = [v for v in vehicles if v.status == 'available']
            if available_vehicles:
                driver = random.choice(active_drivers)
                vehicle = random.choice(available_vehicles)
                
                # Check if driver doesn't already have ongoing duty
                existing_ongoing = Duty.query.filter_by(driver_id=driver.id, status='ongoing').first()
                if not existing_ongoing:
                    vehicle.status = 'assigned'
                    
                    ongoing_duty = Duty(
                        driver_id=driver.id,
                        vehicle_id=vehicle.id,
                        start_time=datetime.now() - timedelta(hours=2),
                        status='ongoing'
                    )
                    db.session.add(ongoing_duty)
                    db.session.flush()
                    
                    # Create start log for ongoing duty
                    start_log = DutyLog(
                        duty_id=ongoing_duty.id,
                        log_type='start',
                        fuel_level='full',
                        odometer=75000,
                        car_condition='clean',
                        remarks='Started duty - vehicle in good condition',
                        created_at=datetime.now() - timedelta(hours=2)
                    )
                    db.session.add(start_log)
        
        # Create test penalties
        if active_drivers:
            for i in range(3):
                driver = random.choice(active_drivers)
                penalty = Penalty(
                    driver_id=driver.id,
                    reason=random.choice([
                        'Late reporting for duty',
                        'Vehicle damage - minor scratch',
                        'Fuel wastage',
                        'Incomplete documentation',
                        'Customer complaint'
                    ]),
                    amount=random.randint(100, 1000),
                    created_at=datetime.now() - timedelta(days=random.randint(1, 15))
                )
                db.session.add(penalty)
        
        # Create revenue target
        existing_target = RevenueTarget.query.first()
        if not existing_target:
            target = RevenueTarget(
                daily_target=2250,
                share_below_target=30,
                share_above_target=70
            )
            db.session.add(target)
        
        # Create sample salary statements
        if active_drivers:
            for driver in active_drivers[:3]:
                # Create salary statement for last month
                last_month = datetime.now() - timedelta(days=30)
                month_year = last_month.strftime('%Y-%m')
                
                existing_statement = SalaryStatement.query.filter_by(
                    driver_id=driver.id, 
                    month_year=month_year
                ).first()
                
                if not existing_statement:
                    total_earnings = random.randint(15000, 35000)
                    penalties_deductions = random.randint(0, 2000)
                    
                    salary_statement = SalaryStatement(
                        driver_id=driver.id,
                        month_year=month_year,
                        total_earnings=total_earnings,
                        penalties_deductions=penalties_deductions,
                        net_salary=total_earnings - penalties_deductions,
                        generated_at=last_month
                    )
                    db.session.add(salary_statement)
        
        db.session.commit()
        print("✅ Test data added successfully!")
        print("\n📋 Test Accounts Created:")
        print("👨‍💼 Admin: phone='admin', password='admin123'")
        print("🚗 Driver 1: phone='9876543210', password='driver123' (Rajesh Kumar)")
        print("🚗 Driver 2: phone='9876543211', password='driver123' (Suresh Patel)")
        print("🚗 Driver 3: phone='9876543212', password='driver123' (Mahesh Singh - Pending)")
        print("🚗 Driver 4: phone='9876543213', password='driver123' (Ramesh Sharma)")
        print("🚗 Driver 5: phone='9876543214', password='driver123' (Ganesh Rao - Rejected)")
        print("\n🚙 Vehicles: 7 test vehicles added")
        print("📊 Duties: 10 completed duties + 1 ongoing duty")
        print("💰 Penalties: 3 sample penalties")
        print("📈 Revenue targets and salary statements added")

if __name__ == '__main__':
    add_test_data()
