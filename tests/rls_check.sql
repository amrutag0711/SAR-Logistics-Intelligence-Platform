-- Local Postgres check of the schema and RLS policies with a stand-in for Supabase's auth schema.
-- Run on an EMPTY throwaway database only:  psql -v ON_ERROR_STOP=1 -f tests/rls_check.sql
create role anon; create role authenticated;
create schema auth;
create table auth.users (id uuid primary key);
create function auth.jwt() returns jsonb language sql stable as
  $$ select coalesce(nullif(current_setting('request.jwt.claims', true), ''), '{}')::jsonb $$;
create function auth.uid() returns uuid language sql stable as
  $$ select (auth.jwt() ->> 'sub')::uuid $$;
grant usage on schema auth to anon, authenticated;
grant usage on schema public to anon, authenticated;
insert into auth.users values ('00000000-0000-0000-0000-00000000000a'),
                              ('00000000-0000-0000-0000-00000000000b');
\i supabase/schema.sql
\i supabase/rls_policies.sql

set role authenticated;
set request.jwt.claims = '{"sub":"00000000-0000-0000-0000-00000000000a"}';
insert into enquiries (customer, contact, mode, origin, destination, expected_volume, follow_up_date)
values ('A Co', 'a@a.in', 'Sea', 'INNSA', 'DEHAM', '1 FCL', current_date);

set request.jwt.claims = '{"sub":"00000000-0000-0000-0000-00000000000b"}';
do $$
declare n int;
begin
  select count(*) into n from enquiries;            assert n = 0, 'B can read A rows';
  update enquiries set stage = 'Won';  get diagnostics n = row_count; assert n = 0, 'B can update';
  delete from enquiries;               get diagnostics n = row_count; assert n = 0, 'B can delete';
  begin
    insert into enquiries (customer, contact, mode, origin, destination, expected_volume,
                           follow_up_date, salesperson_id)
    values ('x','x@x.in','Sea','a','b','1',current_date,'00000000-0000-0000-0000-00000000000a');
    raise exception 'B inserted a row owned by A';
  exception when insufficient_privilege then null;
  end;
end $$;

set request.jwt.claims = '{"sub":"00000000-0000-0000-0000-00000000000b","app_metadata":{"role":"manager"}}';
do $$
declare n int;
begin
  select count(*) into n from enquiries;            assert n = 1, 'manager cannot read';
  update enquiries set stage = 'Won';  get diagnostics n = row_count; assert n = 0, 'manager can update';
end $$;

set request.jwt.claims = '{"sub":"00000000-0000-0000-0000-00000000000a"}';
update enquiries set stage = 'Quoted', salesperson_id = '00000000-0000-0000-0000-00000000000b';
do $$ begin
  assert (select salesperson_id::text like '%a' and stage = 'Quoted' from enquiries), 'owner changed';
end $$;

set role anon;
do $$ begin
  perform 1 from enquiries;
  raise exception 'anon can read';
exception when insufficient_privilege then null;
end $$;
reset role;
\echo ALL RLS CHECKS PASSED
