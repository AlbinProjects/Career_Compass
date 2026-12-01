-- Phase 5: latest student assessment snapshot, isolated by authenticated user.
create table if not exists public.assessment_snapshots (
  user_id uuid primary key references auth.users(id) on delete cascade,
  assessment_data jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

alter table public.assessment_snapshots enable row level security;

-- Students may read and update only their own saved assessment snapshot.
drop policy if exists "Students read own assessment snapshot" on public.assessment_snapshots;
create policy "Students read own assessment snapshot"
  on public.assessment_snapshots for select to authenticated
  using (auth.uid() = user_id);

drop policy if exists "Students insert own assessment snapshot" on public.assessment_snapshots;
create policy "Students insert own assessment snapshot"
  on public.assessment_snapshots for insert to authenticated
  with check (auth.uid() = user_id);

drop policy if exists "Students update own assessment snapshot" on public.assessment_snapshots;
create policy "Students update own assessment snapshot"
  on public.assessment_snapshots for update to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

create or replace function public.set_assessment_snapshot_updated_at()
returns trigger language plpgsql as $$
begin new.updated_at = now(); return new; end;
$$;

drop trigger if exists assessment_snapshots_updated_at on public.assessment_snapshots;
create trigger assessment_snapshots_updated_at
before update on public.assessment_snapshots
for each row execute function public.set_assessment_snapshot_updated_at();

comment on table public.assessment_snapshots is
  'Latest user-owned copy of existing CareerCompass assessment outputs. Values are provided by the signed-in student app and are not independently verified.';
