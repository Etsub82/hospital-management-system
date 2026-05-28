-- ============================================================
-- DOCTOR DATABASE SCHEMA + RLS POLICIES
-- Run this in Supabase SQL Editor
-- ============================================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ============================================================
-- ROLES ENUM
-- ============================================================
CREATE TYPE user_role AS ENUM ('admin', 'manager', 'doctor');

-- ============================================================
-- USERS TABLE (auth layer)
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role user_role NOT NULL DEFAULT 'doctor',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- DOCTORS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS doctors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    specialization TEXT NOT NULL,
    license_number TEXT UNIQUE NOT NULL,
    phone TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- PATIENTS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS patients (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    full_name TEXT NOT NULL,
    date_of_birth DATE,
    gender TEXT CHECK (gender IN ('male', 'female', 'other')),
    phone TEXT,
    email TEXT,
    address TEXT,
    emergency_contact TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- MEDICAL RECORDS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS medical_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    doctor_id UUID NOT NULL REFERENCES doctors(id) ON DELETE CASCADE,
    visit_date DATE NOT NULL DEFAULT CURRENT_DATE,
    diagnosis TEXT NOT NULL,
    treatment TEXT,
    prescription TEXT,
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- APPOINTMENTS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS appointments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    doctor_id UUID NOT NULL REFERENCES doctors(id) ON DELETE CASCADE,
    appointment_date TIMESTAMPTZ NOT NULL,
    status TEXT DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'completed', 'cancelled')),
    reason TEXT,
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- ROW LEVEL SECURITY (RLS)
-- ============================================================

ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE doctors ENABLE ROW LEVEL SECURITY;
ALTER TABLE patients ENABLE ROW LEVEL SECURITY;
ALTER TABLE medical_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE appointments ENABLE ROW LEVEL SECURITY;

-- Helper function: get current user's role from session variable
CREATE OR REPLACE FUNCTION current_user_role()
RETURNS TEXT AS $$
  SELECT current_setting('app.user_role', TRUE);
$$ LANGUAGE sql STABLE;

-- Helper function: get current user's id from session variable
CREATE OR REPLACE FUNCTION current_user_id()
RETURNS UUID AS $$
  SELECT current_setting('app.user_id', TRUE)::UUID;
$$ LANGUAGE sql STABLE;

-- Helper function: get current user's doctor id
CREATE OR REPLACE FUNCTION current_doctor_id()
RETURNS UUID AS $$
  SELECT id FROM doctors WHERE user_id = current_user_id();
$$ LANGUAGE sql STABLE;

-- ---- USERS policies ----
-- Admins see all users; users see only themselves
CREATE POLICY users_admin_all ON users
    FOR ALL USING (current_user_role() = 'admin');

CREATE POLICY users_self ON users
    FOR SELECT USING (id = current_user_id());

-- ---- DOCTORS policies ----
-- Admins and managers see all doctors
CREATE POLICY doctors_admin_manager ON doctors
    FOR ALL USING (current_user_role() IN ('admin', 'manager'));

-- Doctors see only their own record
CREATE POLICY doctors_self ON doctors
    FOR SELECT USING (user_id = current_user_id());

-- ---- PATIENTS policies ----
-- Admins and managers see all patients
CREATE POLICY patients_admin_manager ON patients
    FOR ALL USING (current_user_role() IN ('admin', 'manager'));

-- Doctors see only patients they have records or appointments with
CREATE POLICY patients_doctor ON patients
    FOR SELECT USING (
        current_user_role() = 'doctor' AND (
            id IN (SELECT patient_id FROM medical_records WHERE doctor_id = current_doctor_id())
            OR
            id IN (SELECT patient_id FROM appointments WHERE doctor_id = current_doctor_id())
        )
    );

-- ---- MEDICAL RECORDS policies ----
-- Admins and managers see all records
CREATE POLICY records_admin_manager ON medical_records
    FOR ALL USING (current_user_role() IN ('admin', 'manager'));

-- Doctors see only their own records
CREATE POLICY records_doctor ON medical_records
    FOR ALL USING (
        current_user_role() = 'doctor' AND doctor_id = current_doctor_id()
    );

-- ---- APPOINTMENTS policies ----
-- Admins and managers see all appointments
CREATE POLICY appointments_admin_manager ON appointments
    FOR ALL USING (current_user_role() IN ('admin', 'manager'));

-- Doctors see only their own appointments
CREATE POLICY appointments_doctor ON appointments
    FOR ALL USING (
        current_user_role() = 'doctor' AND doctor_id = current_doctor_id()
    );

-- ============================================================
-- DEFAULT ADMIN USER (change password after first login)
-- password: Admin@1234 (bcrypt hashed)
-- ============================================================
INSERT INTO users (email, password_hash, role)
VALUES (
    'admin@hospital.com',
    crypt('Admin@1234', gen_salt('bf')),
    'admin'
) ON CONFLICT DO NOTHING;
