-- ============================================================
-- MIGRATION V2: Appointment alerts + Payment alerts tables
-- Run this in Supabase SQL Editor (only if migration.sql already ran)
-- ============================================================

-- Add receptionist to enum (safe if already exists)
ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'receptionist';

-- ============================================================
-- APPOINTMENT ALERTS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS appointment_alerts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    appointment_id UUID NOT NULL REFERENCES appointments(id) ON DELETE CASCADE,
    alert_type TEXT DEFAULT 'reminder' CHECK (alert_type IN ('reminder', 'cancellation', 'reschedule')),
    sent_via TEXT DEFAULT 'dashboard' CHECK (sent_via IN ('dashboard', 'sms', 'email')),
    is_sent BOOLEAN DEFAULT FALSE,
    scheduled_at TIMESTAMPTZ NOT NULL,
    sent_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- EMPLOYEE PAYMENT ALERTS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS payment_alerts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    doctor_payment_id UUID NOT NULL REFERENCES doctor_payments(id) ON DELETE CASCADE,
    alert_status TEXT DEFAULT 'pending' CHECK (alert_status IN ('pending', 'overdue', 'paid')),
    due_date DATE NOT NULL,
    is_acknowledged BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- RLS
ALTER TABLE appointment_alerts ENABLE ROW LEVEL SECURITY;
ALTER TABLE payment_alerts ENABLE ROW LEVEL SECURITY;

CREATE POLICY appt_alerts_admin_manager ON appointment_alerts
    FOR ALL USING (current_user_role() IN ('admin', 'manager', 'receptionist'));

CREATE POLICY payment_alerts_admin ON payment_alerts
    FOR ALL USING (current_user_role() IN ('admin', 'manager'));

-- ============================================================
-- INDEXES for performance
-- ============================================================
CREATE INDEX IF NOT EXISTS idx_medical_records_doctor_id ON medical_records(doctor_id);
CREATE INDEX IF NOT EXISTS idx_medical_records_patient_id ON medical_records(patient_id);
CREATE INDEX IF NOT EXISTS idx_appointments_doctor_id ON appointments(doctor_id);
CREATE INDEX IF NOT EXISTS idx_appointments_patient_id ON appointments(patient_id);
CREATE INDEX IF NOT EXISTS idx_appointments_date ON appointments(appointment_date);
CREATE INDEX IF NOT EXISTS idx_doctors_user_id ON doctors(user_id);
CREATE INDEX IF NOT EXISTS idx_invoices_patient_id ON invoices(patient_id);
CREATE INDEX IF NOT EXISTS idx_doctor_payments_doctor_id ON doctor_payments(doctor_id);
