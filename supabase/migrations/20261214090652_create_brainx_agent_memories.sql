create table public.agent_memories (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  label text not null check (char_length(label) between 1 and 80),
  content text not null check (char_length(content) between 1 and 1000),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index agent_memories_user_created_idx
  on public.agent_memories (user_id, created_at desc);

alter table public.agent_memories enable row level security;

create policy "Users can read their own agent memories"
  on public.agent_memories
  for select to authenticated
  using ((select auth.uid()) = user_id);

create policy "Users can create their own agent memories"
  on public.agent_memories
  for insert to authenticated
  with check ((select auth.uid()) = user_id);

create policy "Users can update their own agent memories"
  on public.agent_memories
  for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

create policy "Users can delete their own agent memories"
  on public.agent_memories
  for delete to authenticated
  using ((select auth.uid()) = user_id);

grant select, insert, update, delete on public.agent_memories to authenticated;
