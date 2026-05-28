ALTER TABLE patients ADD COLUMN IF NOT EXISTS patient_number TEXT UNIQUE;

UPDATE patients p
SET patient_number = sub.pnum
FROM (
    SELECT id,
           'PAT-' || LPAD(CAST(ROW_NUMBER() OVER (ORDER BY created_at) AS TEXT), 5, '0') as pnum
    FROM patients WHERE patient_number IS NULL
) sub
WHERE p.id = sub.id;

CREATE OR REPLACE FUNCTION generate_patient_number()
RETURNS TEXT AS $$
DECLARE
    next_num INTEGER;
BEGIN
    SELECT COALESCE(MAX(CAST(SUBSTRING(patient_number FROM 5) AS INTEGER)), 0) + 1
    INTO next_num FROM patients WHERE patient_number LIKE 'PAT-%';
    RETURN 'PAT-' || LPAD(CAST(next_num AS TEXT), 5, '0');
END;
$$ LANGUAGE plpgsql;
