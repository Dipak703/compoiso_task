create table if not exists tbl_guides (
    guide_id uuid primary key default gen_random_uuid(),
    slug text not null unique,
    app_name text not null,
    difficulty text not null,
    origin text not null,
    guide jsonb not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- Supabase exposes public tables through its REST API; RLS with no policies closes that door.
-- The app connects as the database owner, which is not affected.
alter table tbl_guides enable row level security;
