-- CareerCompass Phase 6: company vacancies and student applications.
-- Apply after migrations 001, 002, 004 and 005.

create table if not exists public.jobs (
  id uuid primary key default gen_random_uuid(),
  company_id uuid not null references public.companies(id) on delete cascade,
  created_by uuid not null references public.profiles(id),
  title text not null check (length(trim(title)) >= 3),
  department text,
  description text not null check (length(trim(description)) >= 30),
  location text not null,
  workplace_type text not null default 'onsite' check (workplace_type in ('onsite','hybrid','remote')),
  employment_type text not null default 'full_time' check (employment_type in ('full_time','part_time','contract','internship','temporary')),
  experience_min_years numeric(5,2) not null default 0 check (experience_min_years >= 0),
  experience_max_years numeric(5,2) check (experience_max_years is null or experience_max_years >= experience_min_years),
  qualification text,
  required_skills text[] not null default '{}',
  preferred_skills text[] not null default '{}',
  salary_min bigint check (salary_min is null or salary_min >= 0),
  salary_max bigint check (salary_max is null or salary_max >= 0),
  currency char(3) not null default 'INR',
  openings integer not null default 1 check (openings between 1 and 10000),
  status text not null default 'draft' check (status in ('draft','published','closed')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (salary_min is null or salary_max is null or salary_max >= salary_min)
);

create table if not exists public.job_applications (
  id uuid primary key default gen_random_uuid(),
  job_id uuid not null references public.jobs(id) on delete cascade,
  applicant_id uuid not null references public.profiles(id) on delete cascade,
  cover_letter text check (cover_letter is null or length(cover_letter) <= 5000),
  status text not null default 'submitted' check (status in ('submitted','reviewing','shortlisted','interview','rejected','hired')),
  recruiter_note text check (recruiter_note is null or length(recruiter_note) <= 2000),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint job_applications_one_per_student unique (job_id, applicant_id)
);

create index if not exists idx_jobs_public_listing on public.jobs(status, created_at desc);
create index if not exists idx_jobs_company on public.jobs(company_id, created_at desc);
create index if not exists idx_jobs_location on public.jobs(location);
create index if not exists idx_job_applications_applicant on public.job_applications(applicant_id, created_at desc);
create index if not exists idx_job_applications_job on public.job_applications(job_id, created_at desc);

create or replace function public.touch_job_updated_at()
returns trigger language plpgsql set search_path = '' as $$
begin new.updated_at = now(); return new; end;
$$;

drop trigger if exists jobs_touch_updated_at on public.jobs;
create trigger jobs_touch_updated_at before update on public.jobs
for each row execute procedure public.touch_job_updated_at();
drop trigger if exists job_applications_touch_updated_at on public.job_applications;
create trigger job_applications_touch_updated_at before update on public.job_applications
for each row execute procedure public.touch_job_updated_at();

alter table public.jobs enable row level security;
alter table public.job_applications enable row level security;

-- Authenticated students can discover published vacancies; company members can
-- also see their own drafts and closed listings.
drop policy if exists jobs_read_published_or_member on public.jobs;
create policy jobs_read_published_or_member on public.jobs
for select to authenticated using (
  status = 'published'
  or exists (select 1 from public.company_members cm where cm.company_id = jobs.company_id and cm.user_id = (select auth.uid()))
);

drop policy if exists jobs_insert_company_member on public.jobs;
create policy jobs_insert_company_member on public.jobs
for insert to authenticated with check (
  created_by = (select auth.uid())
  and exists (
    select 1 from public.company_members cm
    where cm.company_id = jobs.company_id and cm.user_id = (select auth.uid())
  )
  and exists (select 1 from public.profiles p where p.id = (select auth.uid()) and p.role = 'company')
  and (status <> 'published' or exists (
    select 1 from public.companies c where c.id = jobs.company_id and c.verification_status = 'verified'
  ))
);

drop policy if exists jobs_update_company_member on public.jobs;
create policy jobs_update_company_member on public.jobs
for update to authenticated using (
  exists (select 1 from public.company_members cm where cm.company_id = jobs.company_id and cm.user_id = (select auth.uid()))
) with check (
  exists (select 1 from public.company_members cm where cm.company_id = jobs.company_id and cm.user_id = (select auth.uid()))
  and (status <> 'published' or exists (
    select 1 from public.companies c where c.id = jobs.company_id and c.verification_status = 'verified'
  ))
);

drop policy if exists jobs_delete_company_member on public.jobs;
create policy jobs_delete_company_member on public.jobs
for delete to authenticated using (
  exists (select 1 from public.company_members cm where cm.company_id = jobs.company_id and cm.user_id = (select auth.uid()))
);

-- Students may create and read only their own applications. Company members may
-- read applications for jobs owned by their company and update their status.
drop policy if exists applications_read_applicant_or_company on public.job_applications;
create policy applications_read_applicant_or_company on public.job_applications
for select to authenticated using (
  applicant_id = (select auth.uid())
  or exists (
    select 1 from public.jobs j join public.company_members cm on cm.company_id = j.company_id
    where j.id = job_applications.job_id and cm.user_id = (select auth.uid())
  )
);

drop policy if exists applications_insert_student on public.job_applications;
create policy applications_insert_student on public.job_applications
for insert to authenticated with check (
  applicant_id = (select auth.uid())
  and exists (select 1 from public.profiles p where p.id = (select auth.uid()) and p.role = 'student')
  and exists (select 1 from public.jobs j where j.id = job_applications.job_id and j.status = 'published')
);

drop policy if exists applications_update_company on public.job_applications;
create policy applications_update_company on public.job_applications
for update to authenticated using (
  exists (
    select 1 from public.jobs j join public.company_members cm on cm.company_id = j.company_id
    join public.companies c on c.id = j.company_id
    where j.id = job_applications.job_id and cm.user_id = (select auth.uid()) and c.verification_status = 'verified'
  )
) with check (
  exists (
    select 1 from public.jobs j join public.company_members cm on cm.company_id = j.company_id
    join public.companies c on c.id = j.company_id
    where j.id = job_applications.job_id and cm.user_id = (select auth.uid()) and c.verification_status = 'verified'
  )
);

comment on table public.jobs is 'Structured company vacancies used by student job search and future AI matching.';
comment on table public.job_applications is 'Student applications; recruiter status updates are auditable by timestamps.';

-- Verified company identity can be displayed on public vacancy cards.
drop policy if exists companies_read_verified_for_jobseekers on public.companies;
create policy companies_read_verified_for_jobseekers on public.companies
for select to authenticated using (verification_status = 'verified');

-- A recruiter may see the basic identity of a student only after that student
-- has applied to a vacancy owned by the recruiter's company.
drop policy if exists profiles_read_applicants_for_company on public.profiles;
create policy profiles_read_applicants_for_company on public.profiles
for select to authenticated using (
  exists (
    select 1
    from public.job_applications ja
    join public.jobs j on j.id = ja.job_id
    join public.company_members cm on cm.company_id = j.company_id
    join public.companies c on c.id = j.company_id
    where ja.applicant_id = profiles.id
      and cm.user_id = (select auth.uid())
      and c.verification_status = 'verified'
  )
);
