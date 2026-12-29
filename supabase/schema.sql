-- Run first, in the Supabase SQL editor.
create table if not exists public.enquiries (
    id               uuid primary key default gen_random_uuid(),
    customer         text not null check (length(trim(customer)) between 1 and 200),
    contact          text not null check (length(trim(contact)) between 1 and 200),
    mode             text not null check (mode in ('Sea', 'Air')),
    origin           text not null check (length(trim(origin)) between 1 and 200),
    destination      text not null check (length(trim(destination)) between 1 and 200),
    expected_volume  text not null check (length(trim(expected_volume)) between 1 and 200),
    follow_up_date   date not null,
    stage            text not null default 'New' check (stage in ('New', 'Quoted', 'Won', 'Lost')),
    salesperson_id   uuid not null default auth.uid() references auth.users (id),
    salesperson_name text not null default '',
    created_at       timestamptz not null default now(),
    updated_at       timestamptz not null default now()
);

create index if not exists enquiries_owner_idx on public.enquiries (salesperson_id);
create index if not exists enquiries_follow_up_idx on public.enquiries (follow_up_date);

-- Ownership and creation time cannot be changed; updated_at is set by the server.
create or replace function public.protect_enquiry_columns()
returns trigger language plpgsql as $$
begin
    new.salesperson_id := old.salesperson_id;
    new.created_at := old.created_at;
    new.updated_at := now();
    return new;
end;
$$;

drop trigger if exists enquiries_protect on public.enquiries;
create trigger enquiries_protect before update on public.enquiries
    for each row execute function public.protect_enquiry_columns();
