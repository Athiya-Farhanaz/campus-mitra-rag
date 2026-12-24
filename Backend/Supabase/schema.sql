-- Optional Supabase schema for CMRTC Chatbot query analytics & feedback
-- Run this in your Supabase SQL Editor only if you configure SUPABASE_URL and SUPABASE_KEY.

create table if not exists public.user_queries (
  id uuid default gen_random_uuid() primary key,
  query text not null,
  response text,
  retrieval_mode text,
  created_at timestamptz not null default now()
);

create index if not exists idx_user_queries_created_at
  on public.user_queries (created_at desc);

create table if not exists public.user_feedback (
  id uuid default gen_random_uuid() primary key,
  query text not null,
  response text,
  rating text check (rating in ('up', 'down')) not null,
  comment text,
  created_at timestamptz not null default now()
);

create index if not exists idx_user_feedback_created_at
  on public.user_feedback (created_at desc);
