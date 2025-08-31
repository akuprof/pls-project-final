# Overview

A comprehensive Driver Management System built with Flask that provides separate portals for drivers and administrators. The system manages driver profiles, duty tracking, vehicle assignments, and financial calculations with a mobile-first approach for drivers and a dashboard interface for administrators.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Backend Architecture
- **Framework**: Flask web application with modular blueprint structure
- **Database**: SQLAlchemy ORM with SQLite default (configurable to PostgreSQL via DATABASE_URL)
- **Authentication**: Flask-Login for session management with role-based access (driver/admin)
- **File Handling**: Local file storage in uploads directory with secure filename handling
- **Forms**: WTForms with CSRF protection and file upload validation

## Database Design
- **User Model**: Core authentication with roles (driver/admin)
- **Driver Model**: Extended profile with document storage, status tracking, and relationships
- **Vehicle Model**: Fleet management with status tracking (available/assigned/maintenance)
- **Duty Model**: Work session tracking with start/end times and vehicle assignments
- **Additional Models**: DutyLog, Penalty, SalaryStatement, RevenueTarget for comprehensive tracking

## Frontend Architecture
- **Template Engine**: Jinja2 with Bootstrap 5 for responsive design
- **Mobile-First**: PWA-ready with mobile navigation and touch-friendly interfaces
- **Admin Dashboard**: Data visualization with statistics and management tools
- **Driver Portal**: Simplified mobile interface for duty management and earnings

## File Upload System
- **Security**: Whitelist-based file validation (images: jpg/jpeg/png, documents: pdf)
- **Storage**: Local filesystem with timestamped unique filenames
- **Size Limits**: 16MB maximum file size with configuration flexibility

## Revenue Calculation Logic
- **Tiered System**: Different commission rates below and above daily targets
- **Default Formula**: 30% up to ₹2250 target, 70% above target
- **Configurable**: Admin can adjust targets and commission rates

## Access Control
- **Role-based**: Separate driver and admin functionalities
- **Status-based**: Driver actions restricted by approval status (pending/active/rejected/terminated)
- **Decorator Pattern**: Reusable admin_required decorator for protected routes

# External Dependencies

## Core Dependencies
- **Flask**: Web framework with extensions (SQLAlchemy, Login, WTF)
- **SQLAlchemy**: Database ORM with PostgreSQL/SQLite support
- **Werkzeug**: WSGI utilities including ProxyFix for deployment
- **Bootstrap 5**: Frontend framework via CDN
- **Font Awesome**: Icon library via CDN

## File Storage
- **Local Filesystem**: Upload directory for driver documents and photos
- **Future Migration Ready**: Architecture supports cloud storage integration

## Database Options
- **Development**: SQLite with local file storage
- **Production**: PostgreSQL via DATABASE_URL environment variable
- **Connection Pooling**: Configured for production deployments

## Security Features
- **CSRF Protection**: WTForms integration for form security
- **Password Hashing**: Werkzeug secure password handling
- **File Validation**: Extension and size restrictions on uploads
- **Environment Variables**: Secure configuration for secrets and database URLs