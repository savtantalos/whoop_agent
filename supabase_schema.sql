-- Supabase Database Schema for WHOOP Agent
-- Run this in your Supabase SQL Editor

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Snapshots table: stores daily WHOOP biometric data
CREATE TABLE IF NOT EXISTS snapshots (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    date DATE UNIQUE NOT NULL,
    profile_name TEXT,
    profile_email TEXT,
    
    -- Recovery metrics
    recovery_score INTEGER,
    hrv_rmssd NUMERIC,
    resting_heart_rate INTEGER,
    spo2_pct NUMERIC,
    skin_temp_celsius NUMERIC,
    
    -- Sleep metrics
    sleep_hours NUMERIC,
    sleep_performance INTEGER,
    sleep_efficiency NUMERIC,
    
    -- Strain metrics
    strain NUMERIC,
    kilojoule NUMERIC,
    avg_heart_rate INTEGER,
    max_heart_rate INTEGER,
    
    -- Workouts
    workouts_count INTEGER DEFAULT 0,
    
    -- Raw data (JSONB for flexibility)
    raw_data JSONB,
    
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Daily plans table: stores AI-generated training and diet plans
CREATE TABLE IF NOT EXISTS daily_plans (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    date DATE UNIQUE NOT NULL,
    plan_text TEXT NOT NULL,
    snapshot_id UUID REFERENCES snapshots(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Conversations table: stores chat history
CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id TEXT UNIQUE NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Messages table: stores individual chat messages
CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id TEXT NOT NULL REFERENCES conversations(conversation_id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    timestamp TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_snapshots_date ON snapshots(date DESC);
CREATE INDEX IF NOT EXISTS idx_daily_plans_date ON daily_plans(date DESC);
CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id, timestamp);

-- Create updated_at trigger for snapshots
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_snapshots_updated_at BEFORE UPDATE ON snapshots
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_conversations_updated_at BEFORE UPDATE ON conversations
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Enable Row Level Security (RLS)
ALTER TABLE snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE daily_plans ENABLE ROW LEVEL SECURITY;
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;

-- Create policies (adjust based on your auth requirements)
-- For now, allow all operations (you can restrict this later)
CREATE POLICY "Enable all operations for authenticated users" ON snapshots
    FOR ALL USING (true);

CREATE POLICY "Enable all operations for authenticated users" ON daily_plans
    FOR ALL USING (true);

CREATE POLICY "Enable all operations for authenticated users" ON conversations
    FOR ALL USING (true);

CREATE POLICY "Enable all operations for authenticated users" ON messages
    FOR ALL USING (true);

-- Create a view for easy querying of complete daily data
CREATE OR REPLACE VIEW daily_summary AS
SELECT 
    s.date,
    s.recovery_score,
    s.hrv_rmssd,
    s.resting_heart_rate,
    s.sleep_hours,
    s.sleep_performance,
    s.strain,
    s.workouts_count,
    dp.plan_text,
    s.created_at
FROM snapshots s
LEFT JOIN daily_plans dp ON s.date = dp.date
ORDER BY s.date DESC;

-- Grant access to the view
GRANT SELECT ON daily_summary TO authenticated;
GRANT SELECT ON daily_summary TO anon;
