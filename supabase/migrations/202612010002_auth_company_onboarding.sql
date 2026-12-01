-- CareerCompass Phase 2: secure company onboarding.
-- Apply after 202612010001_initial_platform.sql in the Supabase SQL Editor.
-- Company roles and memberships are assigned only through this server-only RPC.

create or replace function public.register_company_for_user(
  p_user_id uuid,
  p_name text,
  p_website text default null,
  p_industry text default null,
  p_description text default null
)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
  new_company_id uuid;
  current_role text;
begin
  if coalesce(auth.role(), '') <> 'service_role' then
    raise exception 'Company onboarding must be performed by the trusted application server';
  end if;

  if p_name is null or length(trim(p_name)) < 2 then
    raise exception 'Company name must contain at least 2 characters';
  end if;

  select role into current_role
  from public.profiles
  where id = p_user_id
  for update;

  if current_role is null then
    raise exception 'User profile was not found';
  end if;

  if current_role = 'company' then
    raise exception 'This account already has a company profile';
  end if;

  if current_role <> 'student' then
    raise exception 'This account is not eligible for company onboarding';
  end if;

  insert into public.companies (name, website, industry, description, created_by)
  values (trim(p_name), nullif(trim(p_website), ''), nullif(trim(p_industry), ''), nullif(trim(p_description), ''), p_user_id)
  returning id into new_company_id;

  insert into public.company_members (company_id, user_id, member_role)
  values (new_company_id, p_user_id, 'owner');

  update public.profiles
  set role = 'company', updated_at = now()
  where id = p_user_id;

  return new_company_id;
end;
$$;

revoke all on function public.register_company_for_user(uuid, text, text, text, text) from public, anon, authenticated;
grant execute on function public.register_company_for_user(uuid, text, text, text, text) to service_role;

create index if not exists idx_companies_verification_created_at
  on public.companies(verification_status, created_at desc);

-- Company members can read only their own company membership records.
drop policy if exists "company_members_read_self" on public.company_members;
create policy "company_members_read_self" on public.company_members
for select to authenticated
using (user_id = (select auth.uid()));

-- No client-side INSERT/UPDATE/DELETE policies are added for company ownership,
-- membership, or profile role. Those operations remain server-controlled.

-- Allow trusted Supabase SQL-editor administrators to provision the first
-- platform admin. Normal authenticated users still cannot change their role.
create or replace function public.prevent_profile_role_change()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  if old.role is distinct from new.role
     and coalesce(auth.role(), '') <> 'service_role'
     and current_user <> 'postgres' then
    raise exception 'Profile role changes must be performed by a trusted administrator';
  end if;
  new.updated_at = now();
  return new;
end;
$$;
