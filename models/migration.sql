-- ============================================================
-- MIGRATION: Add receptionist role, billing, doctor payments
-- Run this in Supabase SQL Editor
-- ============================================================

-- Add receptionist to enum
ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'receptionist';

-- ============================================================
-- INVOICES TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS invoices (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    service_description TEXT NOT NULL,
    amount NUMERIC(10,2) NOT NULL,
    payment_status TEXT DEFAULT 'unpaid' CHECK (payment_status IN ('unpaid', 'paid', 'partial')),
    paid_at TIMESTAMPTZ,
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- DOCTOR PAYMENTS TABLE
-- ============================================================
CREATE TABLE IF NOT EXISTS doctor_payments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    doctor_id UUID NOT NULL REFERENCES doctors(id) ON DELETE CASCADE,
    payment_type TEXT NOT NULL CHECK (payment_type IN ('salary', 'commission')),
    amount NUMERIC(10,2) NOT NULL,
    period TEXT,
    notes TEXT,
    paid_at TIMESTAMPTZ DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- RLS for new tables
-- ============================================================
ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
ALTER TABLE doctor_payments ENABLE ROW LEVEL SECURITY;

-- Invoices: admin and manager full access
CREATE POLICY invoices_admin_manager ON invoices
    FOR ALL USING (current_user_role() IN ('admin', 'manager'));

-- Doctor payments: admin full access
CREATE POLICY doctor_payments_admin ON doctor_payments
    FOR ALL USING (current_user_role() = 'admin');

-- Doctors can view their own payment records
CREATE POLICY doctor_payments_self ON doctor_payments
    FOR SELECT USING (
        current_user_role() = 'doctor' AND doctor_id = current_doctor_id()
    );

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
