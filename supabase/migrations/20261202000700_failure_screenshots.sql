-- Screenshot of the last failed browser run, per check: screenshots/<site_id>/<check_id>/last.jpg
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('screenshots', 'screenshots', false, 2097152, array['image/jpeg'])
on conflict (id) do nothing;

-- Owners can read their own sites' screenshots; only the service (secret key) writes.
create policy "owners read screenshots" on storage.objects for select to authenticated
using (bucket_id = 'screenshots' and private.owns_site(((storage.foldername(name))[1])::uuid));
