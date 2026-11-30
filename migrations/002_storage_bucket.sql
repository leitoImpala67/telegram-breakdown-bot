-- Optional SQL alternative to creating the bucket in Storage UI. Private bucket.
insert into storage.buckets (id,name,public,file_size_limit,allowed_mime_types)
values ('breakdown-photos','breakdown-photos',false,10485760,array['image/jpeg','image/png','image/webp'])
on conflict (id) do nothing;
