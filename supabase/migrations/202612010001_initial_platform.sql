-- CareerCompass Phase 1 foundation.
-- Run in Supabase SQL Editor after creating a project.
-- Authentication is provided by Supabase Auth; these tables store application profiles.

create extension if not exists pgcrypto;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  role text not null default 'student' check (role in ('student', 'company', 'admin')),
  full_name text,
  email text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.student_profiles (
  user_id uuid primary key references public.profiles(id) on delete cascade,
  education_level text,
  institution text,
  graduation_year integer,
  skills text[] not null default '{}',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.companies (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  website text,
  industry text,
  description text,
  verification_status text not null default 'pending'
    check (verification_status in ('pending', 'verified', 'rejected')),
  created_by uuid not null references public.profiles(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.company_members (
  company_id uuid not null references public.companies(id) on delete cascade,
  user_id uuid not null references public.profiles(id) on delete cascade,
  member_role text not null default 'owner' check (member_role in ('owner', 'recruiter')),
  created_at timestamptz not null default now(),
  primary key (company_id, user_id)
);

create index if not exists idx_company_members_user on public.company_members(user_id);

-- Create a profile automatically when a user signs up. Role defaults to student;
-- privileged roles must be assigned through a trusted administrative workflow.
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.profiles (id, email, full_name)
  values (
    new.id,
    new.email,
    coalesce(new.raw_user_meta_data ->> 'full_name', '')
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
after insert on auth.users
for each row execute procedure public.handle_new_user();

alter table public.profiles enable row level security;
alter table public.student_profiles enable row level security;
alter table public.companies enable row level security;
alter table public.company_members enable row level security;

-- Users can read and update only their own basic profile. Role changes are not
-- permitted through this policy; a trusted server/admin workflow must handle them.
drop policy if exists "profiles_select_own" on public.profiles;
create policy "profiles_select_own" on public.profiles
for select to authenticated using (id = (select auth.uid()));

-- Prevent users from changing their own role through the profile update API.
create or replace function public.prevent_profile_role_change()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  if old.role is distinct from new.role and coalesce(auth.role(), '') <> 'service_role' then
    raise exception 'Profile role changes must be performed by a trusted administrator';
  end if;
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists protect_profile_role on public.profiles;
create trigger protect_profile_role
before update on public.profiles
for each row execute procedure public.prevent_profile_role_change();

drop policy if exists "profiles_update_own" on public.profiles;
create policy "profiles_update_own" on public.profiles
for update to authenticated using (id = (select auth.uid()))
with check (id = (select auth.uid()));

drop policy if exists "student_profile_select_own" on public.student_profiles;
create policy "student_profile_select_own" on public.student_profiles
for select to authenticated using (user_id = (select auth.uid()));

drop policy if exists "student_profile_insert_own" on public.student_profiles;
create policy "student_profile_insert_own" on public.student_profiles
for insert to authenticated with check (user_id = (select auth.uid()));

drop policy if exists "student_profile_update_own" on public.student_profiles;
create policy "student_profile_update_own" on public.student_profiles
for update to authenticated using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));

drop policy if exists "company_members_read_self" on public.company_members;
create policy "company_members_read_self" on public.company_members
for select to authenticated using (user_id = (select auth.uid()));

drop policy if exists "companies_read_member" on public.companies;
create policy "companies_read_member" on public.companies
for select to authenticated using (
  exists (select 1 from public.company_members cm
          where cm.company_id = companies.id and cm.user_id = (select auth.uid()))
);

-- Company creation and membership assignment are intentionally deferred to a
-- trusted backend RPC/service after authentication is configured. This avoids
-- allowing users to self-assign company ownership or privileged roles.
