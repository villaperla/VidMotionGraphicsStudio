-- Motion Graphics Studio v2 — esquema Supabase (Postgres, gratis)
-- Cómo usarlo: Supabase → tu proyecto → SQL Editor → pega todo esto → Run.
-- Crea las tablas `videos` y `settings_backup` que usa services/backup.py.
-- Solo se guardan METADATOS (título, guion, estado). Nunca MP4 ni tokens.

create table if not exists public.videos (
  id text primary key,
  title text not null default '',
  description text default '',
  type text default '',
  style text default '',
  orientation text default '',
  resolution text default '',
  voice text default '',
  status text default '',
  progress int default 0,
  script jsonb default '{}'::jsonb,
  facebook_id text,
  created_at timestamptz not null default now()
);

create table if not exists public.settings_backup (
  id int primary key,
  settings jsonb default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

-- Permite leer/escribir con la service_role key (la app la usa desde el servidor).
-- La anon key NO tiene permisos aquí por diseño: el respaldo lo hace el servidor.
alter table public.videos enable row level security;
alter table public.settings_backup enable row level security;

drop policy if exists "service_role full access videos" on public.videos;
create policy "service_role full access videos" on public.videos
  for all to service_role using (true) with check (true);

drop policy if exists "service_role full access settings" on public.settings_backup;
create policy "service_role full access settings" on public.settings_backup
  for all to service_role using (true) with check (true);
