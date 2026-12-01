-- CareerCompass Phase 7: private applicant resumes and AI-assisted matching.
-- Apply after migrations 001, 002, 004, 005 and 006.

alter table public.job_applications
  add column if not exists consent_to_ai_screening boolean not null default false,
  add column if not exists resume_storage_path text,
  add column if not exists resume_file_name text,
  add column if not exists resume_content_type text,
  add column if not exists ai_match_report jsonb,
  add column if not exists ai_match_updated_at timestamptz;

create index if not exists idx_job_applications_ai_match
  on public.job_applications (job_id, ai_match_updated_at desc)
  where ai_match_report is not null;

-- The bucket is private. Files are uploaded/downloaded only by the FastAPI
-- server using its server-side service-role key. No browser-facing storage
-- policies are created for this bucket.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'job-application-resumes',
  'job-application-resumes',
  false,
  5242880,
  array['application/pdf','application/vnd.openxmlformats-officedocument.wordprocessingml.document']
)
on conflict (id) do update set
  public = false,
  file_size_limit = 5242880,
  allowed_mime_types = excluded.allowed_mime_types;

comment on column public.job_applications.consent_to_ai_screening is
  'Applicant opt-in for AI-assisted resume processing for this application.';
comment on column public.job_applications.ai_match_report is
  'Evidence-based assistive candidate/job comparison; not an automated hiring decision.';

create or replace function public.set_application_ai_match_updated_at()
returns trigger language plpgsql set search_path = '' as $$
begin
  if new.ai_match_report is distinct from old.ai_match_report then
    new.ai_match_updated_at = now();
  end if;
  return new;
end;
$$;

drop trigger if exists job_applications_ai_match_timestamp on public.job_applications;
create trigger job_applications_ai_match_timestamp
before update on public.job_applications
for each row execute procedure public.set_application_ai_match_updated_at();
