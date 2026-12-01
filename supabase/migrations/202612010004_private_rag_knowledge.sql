-- Phase 4: private per-student RAG documents using pgvector.
-- Run after migrations 001 and 002 in the Supabase SQL editor.
create extension if not exists vector with schema extensions;

create table if not exists public.rag_documents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  filename text not null check (char_length(filename) between 1 and 255),
  created_at timestamptz not null default now()
);

create table if not exists public.rag_document_chunks (
  id bigint generated always as identity primary key,
  document_id uuid not null references public.rag_documents(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  chunk_number integer not null check (chunk_number > 0),
  content text not null,
  embedding extensions.vector(384) not null,
  created_at timestamptz not null default now(),
  unique(document_id, chunk_number)
);

create index if not exists rag_documents_user_created_idx on public.rag_documents(user_id, created_at desc);
create index if not exists rag_chunks_user_document_idx on public.rag_document_chunks(user_id, document_id);
create index if not exists rag_chunks_embedding_cosine_idx on public.rag_document_chunks using ivfflat (embedding extensions.vector_cosine_ops) with (lists = 100);

alter table public.rag_documents enable row level security;
alter table public.rag_document_chunks enable row level security;

drop policy if exists "Students read own RAG documents" on public.rag_documents;
create policy "Students read own RAG documents" on public.rag_documents
  for select to authenticated using (user_id = auth.uid());
drop policy if exists "Students read own RAG chunks" on public.rag_document_chunks;
create policy "Students read own RAG chunks" on public.rag_document_chunks
  for select to authenticated using (user_id = auth.uid());


drop policy if exists "Students add own RAG documents" on public.rag_documents;
create policy "Students add own RAG documents" on public.rag_documents
  for insert to authenticated with check (
    user_id = auth.uid() and exists (select 1 from public.profiles where id = auth.uid() and role = 'student')
  );
drop policy if exists "Students delete own RAG documents" on public.rag_documents;
create policy "Students delete own RAG documents" on public.rag_documents
  for delete to authenticated using (user_id = auth.uid());
drop policy if exists "Students add own RAG chunks" on public.rag_document_chunks;
create policy "Students add own RAG chunks" on public.rag_document_chunks
  for insert to authenticated with check (
    user_id = auth.uid() and exists (select 1 from public.profiles where id = auth.uid() and role = 'student')
    and exists (select 1 from public.rag_documents d where d.id = document_id and d.user_id = auth.uid())
  );
grant select, insert, delete on public.rag_documents to authenticated;
grant select, insert on public.rag_document_chunks to authenticated;

create or replace function public.store_rag_document(p_filename text, p_chunks jsonb)
returns uuid
language plpgsql
security invoker
set search_path = public, extensions
as $$
declare
  v_user uuid := auth.uid();
  v_document uuid;
  v_item jsonb;
begin
  if v_user is null then raise exception 'Authentication required'; end if;
  if not exists (select 1 from public.profiles where id = v_user and role = 'student') then
    raise exception 'Student account required';
  end if;
  if p_filename is null or char_length(p_filename) < 1 or char_length(p_filename) > 255 then
    raise exception 'Invalid filename';
  end if;
  if jsonb_typeof(p_chunks) <> 'array' or jsonb_array_length(p_chunks) < 1 or jsonb_array_length(p_chunks) > 60 then
    raise exception 'Invalid chunk list';
  end if;
  insert into public.rag_documents(user_id, filename) values (v_user, p_filename) returning id into v_document;
  for v_item in select value from jsonb_array_elements(p_chunks)
  loop
    insert into public.rag_document_chunks(document_id, user_id, chunk_number, content, embedding)
    values (
      v_document,
      v_user,
      (v_item->>'chunk_number')::integer,
      left(v_item->>'content', 5000),
      (v_item->>'embedding')::extensions.vector(384)
    );
  end loop;
  return v_document;
end;
$$;

create or replace function public.list_my_rag_documents()
returns table(id uuid, filename text, created_at timestamptz, chunk_count bigint)
language sql
security invoker
set search_path = public
as $$
  select d.id, d.filename, d.created_at, count(c.id) as chunk_count
  from public.rag_documents d
  left join public.rag_document_chunks c on c.document_id = d.id and c.user_id = auth.uid()
  where d.user_id = auth.uid()
  group by d.id
  order by d.created_at desc;
$$;

create or replace function public.delete_my_rag_document(p_document_id uuid)
returns void
language sql
security invoker
set search_path = public
as $$
  delete from public.rag_documents where id = p_document_id and user_id = auth.uid();
$$;

create or replace function public.match_my_rag_chunks(
  p_query_embedding extensions.vector(384),
  p_document_ids uuid[] default null,
  p_match_count integer default 6
)
returns table(document_id uuid, filename text, chunk_number integer, content text, similarity real)
language sql
security invoker
set search_path = public, extensions
as $$
  select c.document_id, d.filename, c.chunk_number, c.content,
         (1 - (c.embedding <=> p_query_embedding))::real as similarity
  from public.rag_document_chunks c
  join public.rag_documents d on d.id = c.document_id and d.user_id = auth.uid()
  where c.user_id = auth.uid()
    and (p_document_ids is null or c.document_id = any(p_document_ids))
  order by c.embedding <=> p_query_embedding
  limit greatest(1, least(coalesce(p_match_count, 6), 10));
$$;

grant execute on function public.store_rag_document(text, jsonb) to authenticated;
grant execute on function public.list_my_rag_documents() to authenticated;
grant execute on function public.delete_my_rag_document(uuid) to authenticated;
grant execute on function public.match_my_rag_chunks(extensions.vector, uuid[], integer) to authenticated;
