-- Run second. Salespeople see only their own rows.
-- A manager (app_metadata.role = 'manager', settable only by an administrator) may read all rows.
alter table public.enquiries enable row level security;
alter table public.enquiries force row level security;

revoke all on public.enquiries from anon;
grant select, insert, update, delete on public.enquiries to authenticated;

drop policy if exists enquiries_select on public.enquiries;
create policy enquiries_select on public.enquiries for select to authenticated
    using (salesperson_id = auth.uid()
           or coalesce(auth.jwt() -> 'app_metadata' ->> 'role', '') = 'manager');

drop policy if exists enquiries_insert on public.enquiries;
create policy enquiries_insert on public.enquiries for insert to authenticated
    with check (salesperson_id = auth.uid());

drop policy if exists enquiries_update on public.enquiries;
create policy enquiries_update on public.enquiries for update to authenticated
    using (salesperson_id = auth.uid()) with check (salesperson_id = auth.uid());

drop policy if exists enquiries_delete on public.enquiries;
create policy enquiries_delete on public.enquiries for delete to authenticated
    using (salesperson_id = auth.uid());
