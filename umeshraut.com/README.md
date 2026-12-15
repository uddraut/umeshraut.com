# UmeshRaut.com

A responsive local recreation of the supplied Umesh Raut website reference, with self-hosted fonts and images.

## Run locally

Requires Node.js 20 or newer. No dependency installation is needed.

```powershell
npm.cmd run dev
```

Open http://localhost:3000. The server binds only to the local computer. If port 3000 is in use, set a different port before starting:

```powershell
$env:PORT = '3001'
npm.cmd run dev
```

## Files

- `index.html`: page structure and matching reference copy.
- `styles.css`: desktop, tablet, mobile and dialog styles.
- `app.js`: navigation, educational dialogs and local contact drafts.
- `assets/`: all images, Roboto font and the logo favicon.
- `server.mjs`: dependency-free local HTTP server.

Hero, stock exchange and article illustrations were regenerated from the visual reference using the built-in image generation tool. Exact generation prompts are in `assets/IMAGE-PROMPTS.md`; these illustrations are recreations rather than original source artwork.

The login panel is a local preview, and the contact form explicitly saves drafts in this browser without sending messages. Market article panels contain educational example content, not live market data. No backend services or accounts are configured.

Run `npm.cmd run check` for JavaScript syntax validation.

## GitHub and the dedicated EC2 website

Repository: https://github.com/uddraut/umeshraut.com

The user selected this `umeshraut.com/` folder as the public website. The UMEX research application elsewhere in the repository is a separate project and must be preserved. The existing dedicated EC2 at `13.232.164.76` hosts the static build through Nginx; no Amplify app or additional paid resource is needed. Publication is a deliberate server update after a GitHub push, not an automatic Amplify build.

### Build locally

```powershell
npm.cmd run check
npm.cmd run build
```

The build creates `dist/` with the HTML, CSS, JavaScript, images and fonts used by the public website. It checks local asset references and excludes source documentation, local preview scripts, credentials and QA files. No dependency installation is required. `dist/` is generated and should not be committed.

### Server layout

- Checkout: `/home/ubuntu/umeshraut`; website source: its `umeshraut.com/` subfolder.
- Published files: `/var/www/umeshraut-site/releases/<git-commit>` with `current` pointing to the active release. Only the 10 allowlisted files in `dist/` are served.
- Nginx configuration: [deploy/nginx.conf](deploy/nginx.conf). Both hostnames use the existing certificate; www and HTTP redirect to `https://umeshraut.com`. Public access has no Basic Auth prompt. The old `/404.html` URL redirects to the homepage.
- The previous research service is stopped/disabled on this dedicated instance. Its source, credentials and `/var/lib/umeshraut` database/key are preserved, with a private migration backup under `/var/backups/umeshraut`. The separate original UMEX server remains untouched.
- Certbot's existing timer and Nginx reload hook remain enabled. DNS records do not change for this switch.

### Later website updates

Commit and push reviewed source changes, then run on **this dedicated server only**. These steps leave earlier releases and research data in place:

```bash
set -euo pipefail
cd /home/ubuntu/umeshraut
test "$(git remote get-url origin)" = https://github.com/uddraut/umeshraut.com.git
test "$(git branch --show-current)" = main
test -z "$(git status --porcelain)"
git pull --ff-only origin main
cd umeshraut.com
npm run check
npm run build
UMESHRAUT_SITE_RELEASE="/var/www/umeshraut-site/releases/$(git rev-parse HEAD)"
sudo test ! -e "$UMESHRAUT_SITE_RELEASE"
sudo install -d -m 0755 "$UMESHRAUT_SITE_RELEASE"
sudo cp -R dist/. "$UMESHRAUT_SITE_RELEASE/"
sudo chown -R root:root "$UMESHRAUT_SITE_RELEASE"
sudo find "$UMESHRAUT_SITE_RELEASE" -type d -exec chmod 0755 {} +
sudo find "$UMESHRAUT_SITE_RELEASE" -type f -exec chmod 0644 {} +
sudo test ! -e /var/www/umeshraut-site/current.next
sudo ln -s "$UMESHRAUT_SITE_RELEASE" /var/www/umeshraut-site/current.next
sudo mv -T /var/www/umeshraut-site/current.next /var/www/umeshraut-site/current
curl --fail --silent --show-error -o /dev/null https://umeshraut.com/
```

If the commit's release directory already exists, inspect it rather than overwriting it. A content-only release needs no Nginx restart. Review any Nginx changes separately, back up the active configuration, run `sudo nginx -t`, then reload. Keep previous release paths for a reviewed rollback; do not delete databases or keys.

This deploys the existing static website. It does not enable member authentication, email delivery or live market data; those features need separate backend integration.

`amplify.yml` is retained from the earlier hosting proposal but is not used by this EC2 deployment. Root [PROJECT_STATUS.md](../PROJECT_STATUS.md) records actual publication checks.
