ALTER TABLE app.policy_versions
    ADD COLUMN IF NOT EXISTS jurisdiction text NOT NULL DEFAULT 'US'
    CHECK (jurisdiction IN ('US', 'CA', 'NY'));
