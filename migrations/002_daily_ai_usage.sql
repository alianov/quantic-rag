CREATE TABLE IF NOT EXISTS app.daily_ai_usage (
    usage_date date PRIMARY KEY,
    messages integer NOT NULL CHECK (messages BETWEEN 1 AND 50)
);
