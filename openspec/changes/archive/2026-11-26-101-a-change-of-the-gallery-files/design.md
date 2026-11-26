# Design

## Decisions
- The header comes from Traefik, in the Kustomize component of the gallery. The route `/gallery` is more specific than `/`, so Traefik uses it for the page, as it uses `/storage/tiles` before `/storage`.
- The value is `no-cache`, not `no-store`. A browser can keep the files and asks the origin if they changed, so a load with no change costs four short 304 replies.
- The tiles keep the default times of Cloudflare. A tile file does not change after the tiler wrote it.

## Rejected alternatives
- A `.htaccess` file with `Header set` in the ConfigMap of the page: rejected. `apachectl -M` in the Pixelfed image shows no `headers_module` and no `expires_module`.
- File names with a hash of the content: rejected. Kustomize has no step that writes the names into `index.html` and into the `import` lines of `gallery.js`, so the change would add a build step for four files.
- A cache rule or a purge in the Cloudflare dashboard: rejected. It is a setting outside this repository, and a purge is a step at each change of the page.
